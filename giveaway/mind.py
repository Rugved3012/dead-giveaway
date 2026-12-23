"""The language model: lets it speak, and reads the numbers inside it while it does."""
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

    def text(self, messages):
        return self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)

    @torch.inference_mode()
    def reply(self, chats, temperature=0.8, top_p=0.95, most=60, seed=None):
        """One reply for each chat."""
        if seed is not None:
            torch.manual_seed(seed)
        x = self.tok([self.text(c) for c in chats], return_tensors="pt", padding=True).to(0)
        how = dict(do_sample=True, temperature=temperature, top_p=top_p) if temperature else dict(do_sample=False, temperature=None, top_p=None, top_k=None)
        y = self.model.generate(**x, max_new_tokens=most, pad_token_id=self.tok.pad_token_id, **how)
        return self.tok.batch_decode(y[:, x["input_ids"].shape[1]:], skip_special_tokens=True)

    @torch.inference_mode()
    def read(self, chats, replies, marks, layers):
        """Its inner state while it says part of a reply.

        `marks` gives, for each reply, the first and last character of the part to look at. Returns two arrays of
        shape (replies, layers, width): the state just before that part begins, and the average over the part.
        """
        heads = [self.text(c) for c in chats]
        x = self.tok([h + r for h, r in zip(heads, replies)], return_tensors="pt", padding=True, return_offsets_mapping=True)
        at = x.pop("offset_mapping").numpy()
        out = self.model.model(**x.to(0), output_hidden_states=True, use_cache=False).hidden_states
        before, during = [], []
        for i, (h, (a, b)) in enumerate(zip(heads, marks)):
            inside = np.where((at[i, :, 1] > len(h) + a) & (at[i, :, 0] < len(h) + b) & (at[i, :, 1] > at[i, :, 0]))[0]
            first, last = int(inside[0]), int(inside[-1])
            before.append(torch.stack([out[l][i, first - 1].float() for l in layers]).cpu())
            during.append(torch.stack([out[l][i, first:last + 1].float().mean(0) for l in layers]).cpu())
        return torch.stack(before).numpy(), torch.stack(during).numpy()

    @torch.inference_mode()
    def choose(self, chats, words):
        """How likely each of these one-word answers is, as shares that add up to 1."""
        x = self.tok([self.text(c) for c in chats], return_tensors="pt", padding=True).to(0)
        last = self.model(**x, logits_to_keep=1).logits[:, -1].float()
        ids = [self.tok(w, add_special_tokens=False)["input_ids"][0] for w in words]
        if len(set(ids)) < len(ids):
            raise ValueError("two of these words start the same way")
        return last[:, ids].softmax(-1).cpu().numpy()

    @torch.inference_mode()
    def trace(self, chat, reply, mark, layer):
        """The pieces of the marked part of a reply, each with the AI's inner state at that moment."""
        head = self.text(chat)
        x = self.tok(head + reply, return_tensors="pt", return_offsets_mapping=True)
        at = x.pop("offset_mapping")[0].numpy()
        states = self.model.model(**x.to(0), output_hidden_states=True, use_cache=False).hidden_states[layer][0]
        a, b = len(head) + mark[0], len(head) + mark[1]
        inside = np.where((at[:, 1] > a) & (at[:, 0] < b) & (at[:, 1] > at[:, 0]))[0]
        full = head + reply
        return [full[max(a, at[i, 0]):min(b, at[i, 1])] for i in inside], states[inside.tolist()].float().cpu().numpy()
