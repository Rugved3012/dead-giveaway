#!/bin/bash
# Turns the painted originals in art/ into the smaller files the game loads. Run from the project folder.
set -e
mkdir -p web/public/plates web/public/cards web/public/photos
for f in art/plates/*.png; do ffmpeg -loglevel error -y -i "$f" -c:v libwebp -quality 93 "web/public/plates/$(basename "${f%.png}").webp"; done
for f in art/cards/*.png; do [ -e "$f" ] && ffmpeg -loglevel error -y -i "$f" -vf "scale='min(900,iw)':-1" -c:v libwebp -quality 92 "web/public/cards/$(basename "${f%.png}").webp"; done
for n in vera duke mina otto; do ffmpeg -loglevel error -y -i "art/concept/$n.png" -vf "crop=iw*0.86:iw*1.075:iw*0.07:20,scale=640:-1" -c:v libwebp -quality 88 "web/public/photos/$n.webp"; done
du -sh web/public/*
