#!/usr/bin/env python3
"""Reproducible offline builder for Z790 RX 6800 XT (1002:73bf) OpenCL & MPSGraph overlays on 26B131.
Requires locally obtained Intel Tahoe 25G342 donor root, mounted 25G342 x86_64h dyld cache,
pinned HAO cache_dylib.py, and Intel Xcode/CommandLineTools SDK. Contains no Apple binaries.
"""
import hashlib, pathlib, shutil, struct, subprocess
from uuid import UUID

def sign(path):
    subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", "--timestamp=none", str(path)], check=True)
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", str(path)], check=True)

def normalize_x86_subtype(path):
    data = bytearray(path.read_bytes())
    magic, cpu, subtype, kind = struct.unpack_from("<IIII", data)
    if (magic, cpu, subtype) == (0xFEEDFACF, 0x01000007, 8) and kind in (2, 6, 8):
        struct.pack_into("<I", data, 8, 3)
        path.write_bytes(data)

def build_opencl(donor_root: pathlib.Path, cache_dir: pathlib.Path, extractor: pathlib.Path, py: str, out_dir: pathlib.Path):
    opencl = pathlib.Path("System/Library/Frameworks/OpenCL.framework/Versions/A")
    opengl = pathlib.Path("System/Library/Frameworks/OpenGL.framework/Versions/A")
    cvm_server = opengl / "Libraries/CVMServer"
    amd_backends = (
        opencl / "Libraries/AMDil.dylib",
        opencl / "Libraries/libCLVMAMDilPlugin.dylib",
        opengl / "Libraries/3425AMD/CVMCompiler",
    )
    cache_images = (
        opencl / "Libraries/3425AMD/libcl2module.dylib",
        opengl / "Libraries/3425AMD/libLLVMContainer.dylib",
    )
    agents = (
        pathlib.Path("System/Library/LaunchAgents/com.apple.cvmsCompAgent3425AMD_x86_64.plist"),
        pathlib.Path("System/Library/LaunchAgents/com.apple.cvmsCompAgent3425AMD_x86_64_1.plist"),
    )
    res_dir = donor_root / opencl / "Resources"
    rel_res = [opencl / "Resources" / p.name for p in sorted(list(res_dir.glob("cl_kernel.amd*.pch")) + list(res_dir.glob("runtime.amdil*.bc")))]
    for rel in (*amd_backends, cvm_server, *agents, *rel_res):
        dst = out_dir / "files" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(donor_root / rel, dst)
        dst.chmod((donor_root / rel).stat().st_mode & 0o777)
    for rel in amd_backends:
        normalize_x86_subtype(out_dir / "files" / rel)
        sign(out_dir / "files" / rel)
    for rel in cache_images:
        dst = out_dir / "files" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([py, "-I", "-B", str(extractor), "extract", str(cache_dir), "x86_64h", f"/{rel}", str(dst)], check=True)
        sign(dst)

def build_mpsgraph(mtl_bundle_src: pathlib.Path, helper_src: pathlib.Path, clang: str, sdk: str, out_dir: pathlib.Path):
    bundle_rel = pathlib.Path("System/Library/Extensions/AMDRadeonX6000MTLDriver.bundle")
    driver_rel = pathlib.Path("Contents/MacOS/AMDRadeonX6000MTLDriver")
    helper_rel = pathlib.Path("Contents/Frameworks/libHAOMPSGraphHeap.dylib")
    dep = "@loader_path/../Frameworks/libHAOMPSGraphHeap.dylib"
    dst_bundle = out_dir / "files" / bundle_rel
    for p in sorted(mtl_bundle_src.rglob("*")):
        rel = p.relative_to(mtl_bundle_src)
        if "_CodeSignature" in rel.parts:
            continue
        t = dst_bundle / rel
        if p.is_dir():
            t.mkdir(parents=True, exist_ok=True)
        elif p.is_file():
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, t)
            t.chmod(p.stat().st_mode & 0o777)
    data = bytearray((dst_bundle / driver_rel).read_bytes())
    magic, cpu, _, kind, count, command_size, _, _ = struct.unpack_from("<8I", data)
    assert (magic, cpu, kind) == (0xFEEDFACF, 0x01000007, 6)
    end = 32 + command_size
    first_section, uuid_offset, cursor = len(data), None, 32
    for _ in range(count):
        cmd, sz = struct.unpack_from("<II", data, cursor)
        if cmd == 0x19:
            sc = struct.unpack_from("<I", data, cursor + 64)[0]
            for i in range(sc):
                off = struct.unpack_from("<I", data, cursor + 72 + 80 * i + 48)[0]
                if off:
                    first_section = min(first_section, off)
        elif cmd == 0x1B:
            uuid_offset = cursor + 8
        cursor += sz
    name = dep.encode() + b"\0"
    length = (24 + len(name) + 7) & ~7
    assert end + length <= first_section and not any(data[end:end + length])
    data[end:end + length] = (struct.pack("<6I", 0x80000018, length, 24, 0, 0, 0) + name).ljust(length, b"\0")
    struct.pack_into("<II", data, 16, count + 1, command_size + length)
    data[uuid_offset:uuid_offset + 16] = UUID(bytes=hashlib.sha256(data).digest()[:16], version=5).bytes
    (dst_bundle / driver_rel).write_bytes(data)
    helper = dst_bundle / helper_rel
    helper.parent.mkdir(exist_ok=True)
    subprocess.run([clang, "-isysroot", sdk, "-arch", "x86_64", "-mmacosx-version-min=26.0", "-O2", "-fobjc-arc", "-dynamiclib", "-install_name", dep, "-framework", "Foundation", "-framework", "Metal", str(helper_src), "-o", str(helper)], check=True)
    for p in (helper, dst_bundle / driver_rel, dst_bundle):
        sign(p)
    subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(dst_bundle)], check=True)
