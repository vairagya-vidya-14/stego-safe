# utils/steg.py

from PIL import Image
import wave
import cv2
import numpy as np
import os
import subprocess



DELIMITER = "#####"


# ---------- IMAGE ENCODE ----------


def encode_image(image_path, message, output_path):
    img = Image.open(image_path)
    img = img.convert('RGB')
    width, height = img.size
    pixels = img.load()

    # Add delimiter to mark end of message
    message += "###"
    message_bits = ''.join([format(ord(c), '08b') for c in message])
    idx = 0

    for y in range(height):

        for x in range(width):
            if idx >= len(message_bits):
                break
            r, g, b = pixels[x, y]

            # Only change the least significant bit, no arithmetic
            r = (r & 0b11111110) | int(message_bits[idx])
            idx += 1
            if idx < len(message_bits):
                g = (g & 0b11111110) | int(message_bits[idx])
                idx += 1
            if idx < len(message_bits):
                b = (b & 0b11111110) | int(message_bits[idx])
                idx += 1

            pixels[x, y] = (r, g, b)

        if idx >= len(message_bits):
            break

    img.save(output_path)


def decode_image(image_path):
    img = Image.open(image_path)
    img = img.convert('RGB')
    width, height = img.size
    pixels = img.load()

    bits = ""
    for y in range(height):
        for x in range(width):
            r, g, b = pixels[x, y]
            bits += str(r & 1)
            bits += str(g & 1)
            bits += str(b & 1)

    chars = []
    for i in range(0, len(bits), 8):
        byte = bits[i:i+8]
        if len(byte) < 8:
            continue
        chars.append(chr(int(byte, 2)))
        if ''.join(chars).endswith("###"):
            return ''.join(chars)[:-3]

    return ''.join(chars)



# ================= VIDEO =================





# ================= VIDEO ENCODE =================
def encode_video(video_path, secret_message, output_path):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise Exception("Error: Cannot open video file")

    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps    = cap.get(cv2.CAP_PROP_FPS)

    fourcc = cv2.VideoWriter_fourcc(*'XVID')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    secret_message += DELIMITER
    binary_data = ''.join(format(ord(c), '08b') for c in secret_message)
    data_index = 0
    data_len = len(binary_data)

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        for row in range(height):
            for col in range(width):
                for channel in range(3):  # BGR
                    if data_index < data_len:
                        frame[row, col, channel] = (
                            frame[row, col, channel] & 0b11111110
                        ) | int(binary_data[data_index])
                        data_index += 1

        out.write(frame)

    cap.release()
    out.release()


# ================= VIDEO DECODE =================
def decode_video(video_path):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return "Error: Cannot open video file"

    binary_data = ""
    decoded_message = ""

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        for row in range(frame.shape[0]):
            for col in range(frame.shape[1]):
                for channel in range(3):
                    binary_data += str(frame[row, col, channel] & 1)

                    if len(binary_data) == 8:
                        decoded_message += chr(int(binary_data, 2))
                        binary_data = ""

                        if decoded_message.endswith(DELIMITER):
                            cap.release()
                            return decoded_message.replace(DELIMITER, "")

    cap.release()
    return "No hidden message found"





# ================= AUDIO (MP3) =================



# ---------- AUDIO ENCODE ----------
def encode_audio(input_wav, message, output_wav):
    audio = wave.open(input_wav, 'rb')
    frames = bytearray(audio.readframes(audio.getnframes()))
    params = audio.getparams()
    audio.close()

    message += DELIMITER
    bits = ''.join(format(ord(c), '08b') for c in message)

    if len(bits) > len(frames):
        raise ValueError("Message too large for this audio file")

    for i in range(len(bits)):
        frames[i] = (frames[i] & 254) | int(bits[i])

    out = wave.open(output_wav, 'wb')
    out.setparams(params)
    out.writeframes(frames)
    out.close()


# ---------- AUDIO DECODE ----------
def decode_audio(input_wav):
    audio = wave.open(input_wav, 'rb')
    frames = audio.readframes(audio.getnframes())
    audio.close()

    bits = ''.join(str(b & 1) for b in frames)
    message = ""

    for i in range(0, len(bits), 8):
        byte = bits[i:i+8]
        if len(byte) < 8:
            break
        message += chr(int(byte, 2))
        if message.endswith(DELIMITER):
            return message.replace(DELIMITER, "")

    return "No hidden message found"
