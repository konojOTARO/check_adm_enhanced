#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_adm_enhanced.py
增强版 ADM-BWF 检测工具
支持多 chunk 提取、时间检查、ID 检查、必需元素检查、彩色输出
"""

import sys, struct, xml.etree.ElementTree as ET

# 彩色输出
RED = "\033[91m"; GREEN = "\033[92m"; YELLOW = "\033[93m"; RESET = "\033[0m"

# ADM 必需元素
REQUIRED_ELEMENTS = [
    "audioProgramme", "audioContent", "audioObject", "audioPackFormat",
    "audioChannelFormat", "audioStreamFormat", "audioTrackFormat"
]

def parse_time_str(t):
    if t.startswith("PT") and t.endswith("S"):
        try:
            return float(t[2:-1])
        except:
            return None
    parts = t.split(":")
    try:
        if len(parts) == 3:
            h, m, s = int(parts[0]), int(parts[1]), float(parts[2])
            return h * 3600 + m * 60 + s
    except:
        return None
    return None

def read_chunks(wav_path):
    with open(wav_path, "rb") as f:
        riff, size, wave = struct.unpack("<4sI4s", f.read(12))
        if riff != b"RIFF" or wave != b"WAVE":
            raise ValueError("不是有效的 WAV 文件")
        chunks = {}
        while f.tell() < size + 8:
            try:
                cid = f.read(4)
                if len(cid) < 4: break
                csize = struct.unpack("<I", f.read(4))[0]
                data = f.read(csize)
                if csize % 2 == 1:
                    f.read(1)
                chunks[cid.decode(errors="ignore")] = data
            except:
                break
        return chunks

def extract_adm(chunks, out_path):
    for key in ["axml", "bxml"]:
        if key in chunks:
            with open(out_path, "wb") as f:
                f.write(chunks[key])
            return out_path
    return None

def check_adm(xml_path):
    tree = ET.parse(xml_path)
    root = tree.getroot()
    issues = []

    # 必需元素检查
    for tag in REQUIRED_ELEMENTS:
        if not root.findall(f".//{{*}}{tag}"):
            issues.append(f"{RED}❌ 缺少必需元素 <{tag}>{RESET}")

    # ID 关联检查
    ids = {el.attrib.get("audioProgrammeID") for el in root.findall(".//*[@audioProgrammeID]")}
    for elem in root.iter():
        for attr, val in elem.attrib.items():
            if attr.endswith("IDRef") and val not in ids:
                issues.append(f"{YELLOW}⚠️ 未找到 ID 引用: {attr}={val}{RESET}")

    # 时间检查（全局）
    for elem in root.iter():
        start, end = elem.attrib.get("start"), elem.attrib.get("end")
        if start and end:
            s_sec, e_sec = parse_time_str(start), parse_time_str(end)
            if s_sec is None or e_sec is None:
                issues.append(f"{YELLOW}⚠️ 时间格式无效: {start} - {end} ({elem.tag}){RESET}")
            elif s_sec > e_sec:
                issues.append(f"{RED}❌ start > end: {start} - {end} ({elem.tag}){RESET}")

    return issues

def main():
    if len(sys.argv) != 2:
        print(f"用法: python3 {sys.argv[0]} <adm_bwf.wav>")
        sys.exit(1)

    wav_path = sys.argv[1]
    chunks = read_chunks(wav_path)
    print(f"{GREEN}✅ 已读取 WAV 文件 Chunk: {', '.join(chunks.keys())}{RESET}")

    out_xml = wav_path + ".adm.xml"
    if extract_adm(chunks, out_xml):
        print(f"{GREEN}✅ 提取 ADM 元数据到 {out_xml}{RESET}")
        issues = check_adm(out_xml)
        print("\n=== 检查结果 ===")
        if issues:
            for i in issues:
                print(i)
        else:
            print(f"{GREEN}未发现问题{RESET}")
    else:
        print(f"{RED}❌ 未找到 ADM 元数据（axml/bxml chunk）{RESET}")

if __name__ == "__main__":
    main()

