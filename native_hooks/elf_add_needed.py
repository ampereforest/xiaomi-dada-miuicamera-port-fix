#!/usr/bin/env python3
"""Pure-Python 16KB-page-aligned ELF64 DT_NEEDED prepender (patchelf --add-needed equivalent)."""
import struct
import sys
from pathlib import Path

PT_LOAD = 1
PT_DYNAMIC = 2
PF_R = 4
DT_NULL = 0
DT_NEEDED = 1
DT_STRTAB = 5
DT_STRSZ = 10
SHT_STRTAB = 3
SHT_DYNAMIC = 6


def align_up(v: int, a: int) -> int:
    return (v + a - 1) & ~(a - 1)


def add_needed_elf64(in_path: Path, out_path: Path, lib_name: str, page_size: int = 0x4000) -> None:
    data = bytearray(in_path.read_bytes())
    assert data[:4] == b"\x7fELF" and data[4] == 2 and data[5] == 1, "Not ELF64 LE"

    e_phoff = struct.unpack_from("<Q", data, 32)[0]
    e_shoff = struct.unpack_from("<Q", data, 40)[0]
    e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHHHH", data, 54)
    assert e_phentsize == 56 and e_shentsize == 64

    # Parse program headers
    phdrs = []
    for i in range(e_phnum):
        off = e_phoff + i * 56
        p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from("<IIQQQQQQ", data, off)
        phdrs.append([p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align])

    # Parse section headers
    shdrs = []
    for i in range(e_shnum):
        off = e_shoff + i * 64
        shdrs.append(list(struct.unpack_from("<IIQQQQIIQQ", data, off)))

    # Locate PT_DYNAMIC and highest vaddr/file offset
    dyn_ph_idx = None
    max_vaddr = 0
    for i, ph in enumerate(phdrs):
        if ph[0] == PT_DYNAMIC:
            dyn_ph_idx = i
        if ph[0] == PT_LOAD:
            end_v = ph[3] + ph[6]
            if end_v > max_vaddr:
                max_vaddr = end_v
    assert dyn_ph_idx is not None, "No PT_DYNAMIC"

    dyn_off = phdrs[dyn_ph_idx][2]
    dyn_sz = phdrs[dyn_ph_idx][5]
    # Read dynamic entries
    dyn_entries = []
    strtab_vaddr = strtab_sz = None
    for off in range(dyn_off, dyn_off + dyn_sz, 16):
        tag, val = struct.unpack_from("<qQ", data, off)
        dyn_entries.append([tag, val])
        if tag == DT_STRTAB:
            strtab_vaddr = val
        elif tag == DT_STRSZ:
            strtab_sz = val
        if tag == DT_NULL:
            break
    assert strtab_vaddr is not None and strtab_sz is not None

    # Translate strtab_vaddr -> file offset
    strtab_off = None
    for ph in phdrs:
        if ph[0] == PT_LOAD and ph[3] <= strtab_vaddr < ph[3] + ph[5]:
            strtab_off = ph[2] + (strtab_vaddr - ph[3])
            break
    assert strtab_off is not None

    old_dynstr = bytes(data[strtab_off : strtab_off + strtab_sz])
    # Check if already present
    needle = lib_name.encode("utf-8") + b"\x00"
    new_str_off = len(old_dynstr)
    new_dynstr = old_dynstr + needle

    # Place new R PT_LOAD segment at 16KB-aligned file offset & vaddr (vaddr % page_size == file_off % page_size == 0)
    # Layout inside new R PT_LOAD:
    #   [0 .. phdr_tbl_sz]     = relocated PHDR table (e_phnum + 1 entries)
    #   [str_rel .. ]          = new .dynstr (old .dynstr + lib_name\0)
    #   [dyn_rel .. ]          = new .dynamic (prepended DT_NEEDED + updated DT_STRTAB/DT_STRSZ)
    old_shdrs_end = e_shoff + e_shnum * 64
    base_end = max(len(data), old_shdrs_end)
    new_seg_off = align_up(base_end, page_size)
    new_seg_vaddr = align_up(max(max_vaddr, new_seg_off), page_size)

    new_phnum = e_phnum + 1
    new_phdr_sz = new_phnum * 56
    new_str_rel = align_up(new_phdr_sz, 8)
    new_str_vaddr = new_seg_vaddr + new_str_rel
    new_str_foff = new_seg_off + new_str_rel

    new_dyn_rel = align_up(new_str_rel + len(new_dynstr), 8)
    new_dyn_vaddr = new_seg_vaddr + new_dyn_rel
    new_dyn_off = new_seg_off + new_dyn_rel

    new_dyn_entries = [[DT_NEEDED, new_str_off]]
    for tag, val in dyn_entries:
        if tag == DT_STRTAB:
            new_dyn_entries.append([tag, new_str_vaddr])
        elif tag == DT_STRSZ:
            new_dyn_entries.append([tag, len(new_dynstr)])
        else:
            new_dyn_entries.append([tag, val])
    if not new_dyn_entries or new_dyn_entries[-1][0] != DT_NULL:
        new_dyn_entries.append([DT_NULL, 0])

    new_dyn_bytes = b"".join(struct.pack("<qQ", t, v) for t, v in new_dyn_entries)
    new_seg_sz = new_dyn_rel + len(new_dyn_bytes)

    # Update PT_DYNAMIC and PT_PHDR
    phdrs[dyn_ph_idx][1] = PF_R
    phdrs[dyn_ph_idx][2] = new_dyn_off
    phdrs[dyn_ph_idx][3] = new_dyn_vaddr
    phdrs[dyn_ph_idx][4] = new_dyn_vaddr
    phdrs[dyn_ph_idx][5] = len(new_dyn_bytes)
    phdrs[dyn_ph_idx][6] = len(new_dyn_bytes)

    for ph in phdrs:
        if ph[0] == 6:  # PT_PHDR
            ph[2] = new_seg_off
            ph[3] = new_seg_vaddr
            ph[4] = new_seg_vaddr
            ph[5] = new_phdr_sz
            ph[6] = new_phdr_sz

    phdrs.append([PT_LOAD, PF_R, new_seg_off, new_seg_vaddr, new_seg_vaddr, new_seg_sz, new_seg_sz, page_size])
    phdr_bytes = b"".join(struct.pack("<IIQQQQQQ", *ph) for ph in phdrs)

    seg_bytes = (
        phdr_bytes
        + b"\x00" * (new_str_rel - len(phdr_bytes))
        + new_dynstr
        + b"\x00" * (new_dyn_rel - (new_str_rel + len(new_dynstr)))
        + new_dyn_bytes
    )
    assert len(seg_bytes) == new_seg_sz

    data.extend(b"\x00" * (new_seg_off - len(data)))
    data.extend(seg_bytes)

    # Update ELF header e_phoff and e_phnum
    struct.pack_into("<Q", data, 32, new_seg_off)
    struct.pack_into("<H", data, 56, new_phnum)

    # Update .dynstr and .dynamic section headers
    shstr_off = shdrs[e_shstrndx][4]
    shstr_sz = shdrs[e_shstrndx][5]
    shstr = bytes(data[shstr_off : shstr_off + shstr_sz])
    for sh in shdrs:
        name_off = sh[0]
        sname = shstr[name_off : shstr.index(0, name_off)].decode(errors="ignore")
        if sname == ".dynstr" and sh[1] == SHT_STRTAB:
            sh[3] = new_str_vaddr
            sh[4] = new_str_foff
            sh[5] = len(new_dynstr)
        elif sname == ".dynamic" and sh[1] == SHT_DYNAMIC:
            sh[3] = new_dyn_vaddr
            sh[4] = new_dyn_off
            sh[5] = len(new_dyn_bytes)

    new_shoff = align_up(len(data), 8)
    data.extend(b"\x00" * (new_shoff - len(data)))
    for sh in shdrs:
        data.extend(struct.pack("<IIQQQQIIQQ", *sh))
    struct.pack_into("<Q", data, 40, new_shoff)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(data)


if __name__ == "__main__":
    add_needed_elf64(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
    print(f"[OK] Added DT_NEEDED={sys.argv[3]} -> {sys.argv[2]}")
