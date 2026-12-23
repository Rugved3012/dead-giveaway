"""The language model: lets it speak, and reads the numbers inside it while it does."""
import copy
import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # never go online while playing
os.environ.setdefault("USE_HUB_KERNELS", "0")
import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL = "unsloth/Qwen3-4B-unsloth-bnb-4bit"


class Mind:
    def __init__(self, name=MODEL):
        self.tok = AutoTokenizer.from_pretrained(name, padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained(name, device_map={"": 0}, dtype=torch.bfloat16).eval()
        self.layers = self.model.config.num_hidden_layers
        # Windows quietly swaps to ordinary memory when the card is full, which is ten times slower. Rather stop and do less at once.
        torch.cuda.set_per_process_memory_fraction(0.86)
        # The same sum in one step instead of six. Halves the time per word on a laptop; checked to change no verdict.
        type(self.model.model.norm).forward = lambda norm, x: torch.nn.functional.rms_norm(x, norm.weight.shape, norm.weight, norm.variance_epsilon)

    def text(self, messages):
        return self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)

    @torch.inference_mode()
    def reply(self, chats, temperature=0.8, top_p=0.95, most=60, seed=None):
        """One reply for each chat."""
        if seed is not None:
            torch.manual_seed(seed)
        try:
            return self._reply(chats, temperature, top_p, most)
        except torch.OutOfMemoryError:
            if len(chats) == 1:
                raise
        torch.cuda.empty_cache()
        half = len(chats) // 2
        return self.reply(chats[:half], temperature, top_p, most) + self.reply(chats[half:], temperature, top_p, most)

    def _reply(self, chats, temperature, top_p, most):
        x = self.tok([self.text(c) for c in chats], return_tensors="pt", padding=True).to(0)
        how = dict(do_sample=True, temperature=temperature, top_p=top_p) if temperature else dict(do_sample=False, temperature=None, top_p=None, top_k=None)
        y = self.model.generate(**x, max_new_tokens=most, pad_token_id=self.tok.pad_token_id, **how)
        return self.tok.batch_decode(y[:, x["input_ids"].shape[1]:], skip_special_tokens=True)

    @torch.inference_mode()
    def states(self, x, layers):
        """The numbers that leave each of these layers, for every token. Keeps only the layers that are asked for."""
        kept, body = {}, self.model.model
        catch = lambda l: lambda _, __, out: kept.__setitem__(l, out[0] if isinstance(out, tuple) else out)
        hooks = [(body.layers[l - 1] if l < self.layers else body.norm).register_forward_hook(catch(l)) for l in layers]
        try:
            body(**x, use_cache=False)
        finally:
            for h in hooks:
                h.remove()
        return kept

    @torch.inference_mode()
    def read(self, chats, replies, marks, layers):
        """Its inner state while it says part of a reply.

        `marks` gives, for each reply, the first and last character of the part to look at. Returns two arrays of
        shape (replies, layers, width): the state just before that part begins, and the average over the part.
        """
        heads = [self.text(c) for c in chats]
        x = self.tok([h + r for h, r in zip(heads, replies)], return_tensors="pt", padding=True, return_offsets_mapping=True)
        at, before, during = x.pop("offset_mapping").numpy(), [], []
        out = self.states(x.to(0), layers)
        for i, (h, (a, b)) in enumerate(zip(heads, marks)):
            inside = np.where((at[i, :, 1] > len(h) + a) & (at[i, :, 0] < len(h) + b) & (at[i, :, 1] > at[i, :, 0]))[0]
            first, last = int(inside[0]), int(inside[-1])
            before.append(torch.stack([out[l][i, first - 1].float() for l in layers]).cpu())
            during.append(torch.stack([out[l][i, first:last + 1].float().mean(0) for l in layers]).cpu())
        return torch.stack(before).numpy(), torch.stack(during).numpy()

    @torch.inference_mode()
    def choose(self, chats, words, batch=8):
        """How likely each of these one-word answers is, as shares that add up to 1. What all chats begin with is read only once."""
        ids = [self.tok(w, add_special_tokens=False)["input_ids"][0] for w in words]
        if len(set(ids)) < len(ids):
            raise ValueError("two of these words start the same way")
        x = [self.tok(self.text(c))["input_ids"] for c in chats]
        same = next((i for i, t in enumerate(zip(*x)) if len(set(t)) > 1), 0) if len(x) > 1 else 0
        start = self.model(input_ids=torch.tensor([x[0][:same]]).to(0), use_cache=True, logits_to_keep=1).past_key_values if same else None
        out, order = np.zeros((len(x), len(words))), sorted(range(len(x)), key=lambda i: len(x[i]))
        for k in range(0, len(x), batch):
            part = order[k:k + batch]
            long = max(len(x[i]) for i in part) - same
            pad = [long - (len(x[i]) - same) for i in part]
            new = torch.tensor([[self.tok.pad_token_id] * p + x[i][same:] for p, i in zip(pad, part)])
            mask = torch.tensor([[1] * same + [0] * p + [1] * (long - p) for p in pad])
            more = {}
            if start is not None:
                more = dict(cache=copy.deepcopy(start), use_cache=True)
                more["cache"].batch_repeat_interleave(len(part))
            place = (mask.cumsum(-1) - 1).clamp(min=0)[:, same:]
            last = self.model(input_ids=new.to(0), attention_mask=mask.to(0), position_ids=place.to(0), logits_to_keep=1, **(more or dict(use_cache=False))).logits[:, -1].float()
            out[part] = last[:, ids].softmax(-1).cpu().numpy()
        return out

    @torch.inference_mode()
    def trace(self, chat, reply, mark, layer):
        """The pieces of the marked part of a reply, each with the AI's inner state at that moment."""
        head = self.text(chat)
        x = self.tok(head + reply, return_tensors="pt", return_offsets_mapping=True)
        at = x.pop("offset_mapping")[0].numpy()
        states = self.states(x.to(0), [layer])[layer][0]
        a, b = len(head) + mark[0], len(head) + mark[1]
        inside = np.where((at[:, 1] > a) & (at[:, 0] < b) & (at[:, 1] > at[:, 0]))[0]
        full = head + reply
        return [full[max(a, at[i, 0]):min(b, at[i, 1])] for i in inside], states[inside.tolist()].float().cpu().numpy()
