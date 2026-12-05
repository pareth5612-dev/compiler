#!/usr/bin/env python3
"""
gentoo_compile.py - A playful simulation of Gentoo emerging/compiling packages.

Run:
    compile
    compile --fast
"""

from __future__ import annotations

import argparse
import os
import random
import shutil
import sys
import time
from datetime import timedelta

# ANSI colors
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
BRIGHT_GREEN = "\033[1;32m"
YELLOW = "\033[33m"
BRIGHT_YELLOW = "\033[1;33m"
CYAN = "\033[36m"
BRIGHT_CYAN = "\033[1;36m"
BLUE = "\033[34m"
BRIGHT_BLUE = "\033[1;34m"
RED = "\033[31m"
MAGENTA = "\033[35m"
WHITE = "\033[37m"

PACKAGES = [
    "sys-libs/glibc-2.40-r5",
    "sys-devel/gcc-14.2.1_p20241221",
    "sys-devel/binutils-2.43-r2",
    "dev-lang/python-3.12.8",
    "sys-kernel/gentoo-sources-6.12.10",
    "dev-libs/openssl-3.3.2-r1",
    "sys-apps/systemd-utils-256.9",
    "dev-build/cmake-3.31.4",
    "dev-lang/rust-1.83.0-r1",
    "www-client/firefox-128.6.0",
    "x11-base/xorg-server-21.1.14",
    "dev-qt/qtbase-6.8.1-r1",
    "sys-apps/portage-3.0.66.1",
    "dev-libs/boost-1.86.0-r1",
    "media-libs/mesa-24.3.3",
    "net-misc/curl-8.11.1-r1",
    "dev-util/llvm-19.1.6",
    "app-editors/vim-9.1.1006",
    "sys-devel/clang-19.1.6",
    "dev-vcs/git-2.47.1",
    "media-video/ffmpeg-7.1",
    "dev-db/sqlite-3.47.2",
    "sys-libs/ncurses-6.5_p20241228",
    "app-shells/bash-5.2_p37",
    "net-libs/nodejs-22.13.0",
    "dev-lang/perl-5.40.0-r1",
    "sys-boot/grub-2.12-r6",
    "x11-libs/gtk+-3.24.43",
    "dev-libs/glib-2.82.4",
    "app-arch/tar-1.35",
    "sys-apps/util-linux-2.40.2",
    "net-misc/openssh-9.9_p1-r2",
    "dev-python/setuptools-75.6.0",
    "sys-fs/e2fsprogs-1.47.1-r1",
    "app-crypt/gnupg-2.4.7-r1",
    "media-libs/harfbuzz-10.2.0",
    "dev-libs/icu-76.1-r1",
    "x11-misc/xdg-utils-1.2.1-r7",
    "sys-process/htop-3.3.0",
    "app-misc/neofetch-7.1.0-r1",
]

CFLAGS = "-O2 -pipe -march=native -fomit-frame-pointer"

CC_FILES = [
    "main.c", "util.c", "parser.c", "lexer.c", "tree.c", "alloc.c", "io.c",
    "buffer.c", "hash.c", "string.c", "path.c", "config.c", "runtime.c",
    "module.c", "cache.c", "net.c", "signal.c", "thread.c", "format.c",
    "object.c", "eval.c", "gc.c", "backend.c", "optimize.c", "codegen.c",
]

CXX_FILES = [
    "engine.cc", "renderer.cc", "shader.cc", "window.cc", "input.cc",
    "audio.cc", "physics.cc", "scene.cc", "texture.cc", "model.cc",
    "compiler.cc", "driver.cc", "passes.cc", "ir.cc", "support.cc",
]

RUST_CRATES = [
    "serde", "tokio", "clap", "regex", "libc", "syn", "quote", "rand",
    "anyhow", "thiserror", "bytes", "log", "memchr", "once_cell",
]

SPINNER = ["-", "\\", "|", "/"]

# Realistic-looking source paths for a kernel/userspace compile wall
KERNEL_DIRS = [
    "arch/x86/kernel", "arch/x86/mm", "arch/x86/crypto", "arch/x86/lib",
    "kernel/sched", "kernel/locking", "kernel/trace", "kernel/time",
    "mm", "fs/ext4", "fs/xfs", "fs/btrfs", "fs/proc", "fs/vfs",
    "net/core", "net/ipv4", "net/ipv6", "net/netfilter",
    "drivers/gpu/drm/i915", "drivers/gpu/drm/amd/amdgpu", "drivers/net/ethernet/intel/e1000e",
    "drivers/nvme/host", "drivers/usb/core", "drivers/pci", "drivers/acpi",
    "sound/pci/hda", "security/selinux", "crypto", "lib", "block", "ipc",
]
KERNEL_FILES = [
    "core", "main", "util", "init", "ioctl", "irq", "trace", "sysfs",
    "memory", "page_alloc", "slab", "mmap", "signal", "fork", "exec",
    "inode", "namei", "file", "super", "dir", "buffer", "journal",
    "tcp", "udp", "route", "dev", "filter", "hooks", "atomic", "mutex",
]
CC_NAMES = ["gcc", "gcc", "gcc", "g++", "clang"]


def eprint(*args, **kwargs):
    try:
        print(*args, **kwargs)
        sys.stdout.flush()
    except BrokenPipeError:
        # Allow piping to head/tail without a traceback.
        try:
            sys.stdout.close()
        finally:
            raise SystemExit(0)


def term_size() -> tuple[int, int]:
    size = shutil.get_terminal_size((100, 30))
    return size.columns, size.lines


def clear_screen() -> None:
    # Clear screen and move cursor to home
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def enter_fullscreen() -> None:
    # Alternate screen buffer + hide cursor + home
    sys.stdout.write("\033[?1049h\033[?25l\033[H")
    sys.stdout.flush()


def exit_fullscreen() -> None:
    # Show cursor + leave alternate screen buffer
    sys.stdout.write("\033[?25h\033[?1049l")
    sys.stdout.flush()


def sleep(s: float, fast: bool) -> None:
    if fast:
        s = max(0.01, s / 8)
    time.sleep(s)


def rand_sleep(a: float, b: float, fast: bool) -> None:
    sleep(random.uniform(a, b), fast)


def progress_bar(prefix: str, total: int, fast: bool, width: int | None = None) -> None:
    cols, _ = term_size()
    if width is None:
        # Leave room for prefix, brackets, percent, and spacing
        width = max(10, min(60, cols - len(prefix) - 16))
    for i in range(total + 1):
        filled = int(width * i / total)
        bar = "#" * filled + "-" * (width - filled)
        pct = int(100 * i / total)
        line = f"  {prefix} [{bar}] {pct:3d}%"
        # Pad to full width to overwrite leftovers cleanly
        sys.stdout.write("\r" + line.ljust(cols - 1))
        sys.stdout.flush()
        rand_sleep(0.01, 0.08, fast)
    print()


def fake_compile_lines(pkg: str, fast: bool) -> None:
    cols, rows = term_size()
    # Pick a "language flavor" based on package name
    if "rust" in pkg or "firefox" in pkg:
        n = random.randint(max(12, rows), max(30, rows * 2))
        for i in range(1, n + 1):
            crate = random.choice(RUST_CRATES)
            ver = f"{random.randint(0,3)}.{random.randint(0,20)}.{random.randint(0,10)}"
            feat = random.choice(["", f" --features {random.choice(['std','alloc','derive','full','runtime'])}", ""])
            eprint(f"   {GREEN}Compiling{RESET} {crate} v{ver}{DIM}{feat}{RESET}")
            rand_sleep(0.01, 0.12, fast)
            if i % 7 == 0:
                bar_w = max(10, min(40, cols - 30))
                done = int(bar_w * i / n)
                eprint(f"    {DIM}Building [{'=' * done}{' ' * (bar_w - done)}] {i}/{n}{RESET}")
        return

    if any(x in pkg for x in ["gtk", "qt", "llvm", "clang", "mesa", "webkit", "gcc"]):
        files = CXX_FILES
        compiler = "x86_64-pc-linux-gnu-g++"
        n = random.randint(max(20, rows), max(40, rows * 2))
    else:
        files = CC_FILES
        compiler = "x86_64-pc-linux-gnu-gcc"
        n = random.randint(max(15, rows // 2), max(30, rows + rows // 2))

    # Flood the screen with compile lines
    for i in range(1, n + 1):
        src = random.choice(files)
        obj = src.rsplit(".", 1)[0] + ".o"
        flags = CFLAGS
        if random.random() < 0.3:
            flags += random.choice([" -fPIC", " -DNDEBUG", " -pthread", " -I./include", " -I/usr/include"])
        line = f"  {CYAN}{compiler}{RESET} {DIM}{flags} -c -o {obj} {src}{RESET}"
        eprint(line)
        rand_sleep(0.005, 0.06, fast)
        if i % max(5, n // 5) == 0:
            eprint(f"  {DIM}[{i}/{n}] {obj}{RESET}")

    # linking step
    rand_sleep(0.03, 0.12, fast)
    target = pkg.split("/")[1].split("-")[0]
    objs = " ".join(random.sample(['main.o','util.o','parser.o','io.o','runtime.o','buffer.o','hash.o','tree.o'], 5))
    eprint(f"  {BRIGHT_CYAN}x86_64-pc-linux-gnu-gcc{RESET} {DIM}-Wl,-O1 -Wl,--as-needed -o {target} {objs}{RESET}")
    rand_sleep(0.02, 0.1, fast)


def fake_kernel_build(fast: bool) -> None:
    _, rows = term_size()
    targets = [
        "scripts/kconfig/conf",
        "arch/x86/entry/syscalls/syscall_64.tbl",
        "kernel/sched/core.o",
        "kernel/sched/fair.o",
        "kernel/locking/mutex.o",
        "drivers/gpu/drm/drm_atomic.o",
        "drivers/gpu/drm/i915/i915_gem.o",
        "net/ipv4/tcp_ipv4.o",
        "net/ipv6/route.o",
        "fs/ext4/inode.o",
        "fs/ext4/namei.o",
        "mm/memory.o",
        "mm/page_alloc.o",
        "drivers/net/ethernet/intel/e1000e/netdev.o",
        "drivers/nvme/host/core.o",
        "sound/pci/hda/hda_intel.o",
        "fs/btrfs/extent_io.o",
        "net/core/dev.o",
        "kernel/trace/trace.o",
        "drivers/usb/core/hub.o",
        "arch/x86/kernel/cpu/microcode/core.o",
        "crypto/aesni-intel_glue.o",
        "security/selinux/hooks.o",
        "drivers/pci/probe.o",
        "drivers/acpi/scan.o",
        "fs/proc/base.o",
        "ipc/sem.o",
    ]
    # emit enough lines to fill the screen
    n = max(len(targets), rows)
    for i in range(n):
        t = targets[i % len(targets)]
        eprint(f"  {CYAN}CC{RESET}      {t}")
        rand_sleep(0.005, 0.06, fast)
    eprint(f"  {BRIGHT_CYAN}AR{RESET}      built-in.a")
    rand_sleep(0.03, 0.1, fast)
    eprint(f"  {BRIGHT_CYAN}LD{RESET}      vmlinux.o")
    rand_sleep(0.06, 0.2, fast)
    eprint(f"  {BRIGHT_CYAN}MODPOST{RESET} Module.symvers")
    rand_sleep(0.04, 0.12, fast)
    eprint(f"  {BRIGHT_CYAN}CC{RESET}      arch/x86/boot/compressed/kaslr.o")
    rand_sleep(0.02, 0.08, fast)
    eprint(f"  {BRIGHT_GREEN}KERNEL{RESET}  arch/x86/boot/bzImage is ready")


def emerge_package(index: int, total: int | str, pkg: str, fast: bool) -> float:
    start = time.time()
    jobs = random.choice([4, 8, 16, 32])
    load = round(random.uniform(1.0, jobs * 1.5), 2)
    cols, _ = term_size()

    eprint()
    eprint(f"{BRIGHT_GREEN}>>> Emerging{RESET} ({BOLD}{index} of {total}{RESET}) {BRIGHT_CYAN}{pkg}::gentoo{RESET}")
    rand_sleep(0.05, 0.2, fast)

    # Fetch
    size = random.randint(2, 180)
    name = pkg.rsplit('-', 1)[0].split('/')[-1]
    ver = pkg.rsplit('-', 1)[-1]
    eprint(f" * {name}-{ver}.tar.xz BLAKE2B SHA512 size ;-) ... {DIM}[ ok ]{RESET}")
    rand_sleep(0.03, 0.12, fast)
    eprint(f">>> Downloading '{BLUE}https://distfiles.gentoo.org/distfiles/{size}MiB/{pkg.replace('/', '_')}.tar.xz{RESET}'")
    progress_bar("download", total=max(20, cols // 2), fast=fast)
    rand_sleep(0.05, 0.15, fast)

    # Unpack
    eprint(f">>> Unpacking source...")
    rand_sleep(0.1, 0.4, fast)
    eprint(f">>> Unpacking {pkg.replace('/', '_')}.tar.xz to /var/tmp/portage/{pkg}/work")
    rand_sleep(0.1, 0.3, fast)
    eprint(f">>> Source unpacked in /var/tmp/portage/{pkg}/work")

    # Prepare / configure
    eprint(f">>> Preparing source in /var/tmp/portage/{pkg}/work/{pkg.split('/')[1]} ...")
    rand_sleep(0.05, 0.2, fast)
    eprint(f">>> Source prepared.")

    eprint(f">>> Configuring source in /var/tmp/portage/{pkg}/work/{pkg.split('/')[1]} ...")
    conf_lines = [
        "checking for a BSD-compatible install... /usr/bin/install -c",
        "checking whether build environment is sane... yes",
        "checking for x86_64-pc-linux-gnu-gcc... x86_64-pc-linux-gnu-gcc",
        "checking whether the C compiler works... yes",
        "checking for C compiler default output file name... a.out",
        "checking for -lcrypto... yes",
        "checking for pkg-config... /usr/bin/pkg-config",
        "checking for python3.12... /usr/bin/python3.12",
        "checking for stdio.h... yes",
        "checking for stdlib.h... yes",
        "checking for strings.h... yes",
        "checking for inttypes.h... yes",
        "checking for stdint.h... yes",
        "checking for unistd.h... yes",
        "checking for zlib... yes",
        "checking for pthread_create in -lpthread... yes",
        "configure: creating ./config.status",
        "config.status: creating Makefile",
        "config.status: creating config.h",
    ]
    for line in random.sample(conf_lines, k=min(len(conf_lines), random.randint(7, len(conf_lines)))):
        eprint(f"  {DIM}{line}{RESET}")
        rand_sleep(0.01, 0.06, fast)
    eprint(f">>> Source configured.")

    # Compile
    eprint(f">>> Compiling source in /var/tmp/portage/{pkg}/work/{pkg.split('/')[1]} ...")
    eprint(f" * MAKEOPTS: {BOLD}-j{jobs} -l{load}{RESET}")
    rand_sleep(0.05, 0.15, fast)

    if "gentoo-sources" in pkg:
        fake_kernel_build(fast)
    else:
        fake_compile_lines(pkg, fast)

    rand_sleep(0.05, 0.2, fast)
    eprint(f">>> Source compiled.")

    # Install
    eprint(f">>> Installing ({pkg}) to /var/tmp/portage/{pkg}/image")
    rand_sleep(0.05, 0.2, fast)
    n_files = random.randint(12, 240)
    progress_bar("install", total=max(18, cols // 3), fast=fast)
    eprint(f">>> Completed installing {BRIGHT_CYAN}{pkg}{RESET} into /var/tmp/portage/{pkg}/image")
    eprint()

    # Merge
    eprint(f">>> Installing ({index} of {total}) {BRIGHT_CYAN}{pkg}::gentoo{RESET}")
    rand_sleep(0.05, 0.2, fast)
    eprint(f" * checking {n_files} files for package collisions")
    rand_sleep(0.05, 0.2, fast)
    eprint(f">>> Merging {pkg} to /")
    rand_sleep(0.05, 0.2, fast)
    eprint(f">>> Safely unmerging already-installed instance...")
    rand_sleep(0.03, 0.12, fast)
    elapsed = time.time() - start
    eprint(f">>> {BRIGHT_GREEN}{pkg}{RESET} merged.")
    eprint(f">>> {DIM}Elapsed: {timedelta(seconds=int(elapsed))}  Jobs: {jobs}  Load avg: {load}{RESET}")

    # Occasional post-install note
    if random.random() < 0.25:
        notes = [
            "Updating environment variables...",
            "Updating .desktop files database...",
            "Regenerating GNU info directory index...",
            "Updating X fontdir indices...",
            "Running gtk-update-icon-cache...",
            "Updating shared library cache...",
        ]
        eprint(f" * {random.choice(notes)}")
        rand_sleep(0.02, 0.1, fast)

    return elapsed


def hr(char: str = "─") -> str:
    cols, _ = term_size()
    return char * max(10, cols - 1)


def print_header(selected: list[str]) -> None:
    cols, rows = term_size()
    total = len(selected)
    eprint(f"{BOLD}{BRIGHT_GREEN}{' Gentoo emerge simulation ':=^{max(10, cols - 1)}}{RESET}")
    eprint()
    eprint(f"{BOLD}{WHITE}These are the packages that would be merged, in order:{RESET}")
    eprint()
    eprint(f"Calculating dependencies... done!")
    eprint(f"Dependency resolution took {random.uniform(0.8, 6.5):.2f} s (backtrack: {random.randint(0,3)})")
    eprint()
    eprint(f"{BOLD}[ebuild  N    ]{RESET} {BRIGHT_CYAN}{'package':<45}{RESET} {'USE flags':<}")
    # Show the package list (fill a good chunk of the screen)
    max_show = max(5, min(len(selected), rows - 12))
    for pkg in selected[:max_show]:
        use = " ".join(random.sample(
            ["X", "ssl", "ipv6", "threads", "zstd", "lz4", "dbus", "policykit",
             "systemd", "udev", "pulseaudio", "opengl", "vulkan", "wayland",
             "gtk", "qt6", "introspection", "jit", "pgo", "lto", "hardened"],
            k=random.randint(4, 9),
        ))
        eprint(f"{BOLD}[ebuild  N    ]{RESET} {BRIGHT_CYAN}{pkg:<45}{RESET} USE=\"{use}\"")
    if len(selected) > max_show:
        eprint(f"  {DIM}... and {len(selected) - max_show} more{RESET}")
    eprint()
    eprint(hr())
    eprint(f"Total: {BOLD}{total}{RESET} packages ({BOLD}{random.randint(1,6)}{RESET} new), "
          f"Size of downloads: {BOLD}{random.randint(200, 4200):,}{RESET} MiB")
    eprint(f"Estimated build time: {BOLD}{random.randint(1, 12)}h {random.randint(0,59)}m{RESET}  "
          f"MAKEOPTS=\"-j{random.choice([8,16,32])}\"  CFLAGS=\"{CFLAGS}\"")
    eprint(hr())
    eprint()


def print_status_line(index: int, total: int | str, pkg: str, phase: str) -> None:
    cols, _ = term_size()
    left = f" >>> [{index}/{total}] {pkg} "
    right = f" {phase} "
    fill = max(1, cols - len(left) - len(right) - 1)
    eprint(f"{BRIGHT_GREEN}{BOLD}{left}{'═' * fill}{right}{RESET}")


def kernel_cc_line() -> str:
    d = random.choice(KERNEL_DIRS)
    f = random.choice(KERNEL_FILES)
    name = f"{d}/{f}.c"
    obj = f"{d}/{f}.o"
    cc = random.choice(CC_NAMES)
    opt = random.choice(["-O2", "-O2", "-Os"])
    warn = "-Wall -Wundef -Werror=strict-prototypes -Wno-trigraphs"
    extra = random.choice([
        "-fno-strict-aliasing -fno-common -fshort-wchar",
        "-pipe -march=native -mtune=native",
        "-include ./include/linux/compiler-version.h",
        "-D__KERNEL__ -DMODULE",
        "-fstack-protector-strong -fcf-protection",
    ])
    return f"  CC      {obj}"


def rich_cc_line() -> str:
    # Kernel-style compile lines (dense, like a real Gentoo/kernel build screen)
    d = random.choice(KERNEL_DIRS)
    f = random.choice(KERNEL_FILES)
    base = f"{d}/{f}"
    r = random.random()
    if r < 0.78:
        return f"  CC      {base}.o"
    if r < 0.86:
        return f"  CC [M]  {base}.o"
    if r < 0.90:
        return f"  LD      {d}/built-in.o"
    if r < 0.94:
        return f"  AR      {d}/built-in.a"
    if r < 0.97:
        return f"  HOSTCC  scripts/{f}.o"
    return f"  CC      arch/x86/{random.choice(['kernel', 'mm', 'lib', 'crypto'])}/{f}.o"


def make_stream_text(cols: int) -> str:
    """Build a chunk of Gentoo-like compile text (no CC lines)."""
    pkg = random.choice(PACKAGES)
    verbs = [
        f">>> Emerging {pkg}::gentoo",
        f">>> Compiling {pkg}",
        f" * checking {random.choice(['USE flags','dependencies','toolchain','environment'])}...",
        f" * running {random.choice(['configure','make','ninja','cmake'])} --jobs={random.choice([4,8,16,32])}",
        f" [ok] {pkg.split('/')[-1]}",
        f" >>> /var/tmp/portage/{pkg}/work",
        f" CFLAGS=\"{CFLAGS}\"",
        f" FEATURE=\"sandbox parallel-install\"",
        f" merging to /",
        f" done.",
    ]
    # Mix short tokens so the stream looks varied while filling the screen.
    pieces = []
    while len(" ".join(pieces)) < cols * 2:
        pieces.append(random.choice(verbs))
    return (" ".join(pieces) + " ")


def wall_mode(fast: bool) -> None:
    """Fill the screen left-to-right, row by row; when it reaches bottom it keeps scrolling down."""
    delay = (0.003 if fast else 0.012) / 1000  # 1000x faster
    color = WHITE

    cols, _rows = term_size()
    cols = max(20, cols)
    width = cols - 1  # avoid last column to prevent terminal auto-wrap

    # One continuous stream of text.
    stream = make_stream_text(cols)
    pos = 0
    col = 0

    def write(s: str) -> None:
        try:
            sys.stdout.write(s)
            sys.stdout.flush()
        except BrokenPipeError:
            try:
                sys.stdout.close()
            finally:
                raise SystemExit(0)

    while True:
        if pos >= len(stream):
            stream = make_stream_text(cols)
            pos = 0

        ch = stream[pos]
        pos += 1
        write(f"{color}{ch}{RESET}")
        col += 1

        # Reached right side -> go down one line and start from left again.
        if col >= width:
            write("\n")
            col = 0

        if delay > 0:
            time.sleep(delay)


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulate Gentoo compiling output (full-screen).")
    parser.add_argument("--packages", "-n", type=int, default=0,
                        help="(classic mode) number of packages to emerge")
    parser.add_argument("--fast", action="store_true", help="Run faster (less waiting)")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducible output")
    parser.add_argument("--no-clear", action="store_true", help="Don't clear the screen before starting")
    parser.add_argument("--no-fullscreen", action="store_true", help="Don't use the terminal alternate screen")
    parser.add_argument("--once", action="store_true", help="(classic mode) emerge selected packages once, then exit")
    parser.add_argument("--classic", action="store_true", help="Show structured emerge steps instead of nonstop compile wall")
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    cols, rows = term_size()

    # Default: nonstop compile wall (like a Gentoo compiling screen). Use --classic for staged emerge.
    wall = not args.classic
    infinite = (args.packages == 0 and not args.once)
    if args.packages and args.packages > 0:
        total = max(1, args.packages)
    else:
        total = max(8, rows // 2)

    # Build a package list (cycle if needed)
    pool = PACKAGES[:]
    random.shuffle(pool)
    selected: list[str] = []
    while len(selected) < total:
        selected.extend(pool)
        random.shuffle(pool)
    selected = selected[:total]

    use_fullscreen = sys.stdout.isatty() and not args.no_fullscreen
    if use_fullscreen:
        enter_fullscreen()
    elif not args.no_clear:
        clear_screen()

    total_elapsed = 0.0
    emerged = 0
    i = 0
    try:
        if wall:
            # Pure full-screen compile spam, nonstop (like a Gentoo build terminal).
            wall_mode(args.fast)
            return 0

        # A quick header, then straight into compile spam (so the screen fills up fast).
        print_header(selected[: min(len(selected), max(6, rows // 4))])
        eprint(f"{BOLD}Would you like to merge these packages? [Yes/No]{RESET} {GREEN}Yes{RESET}")
        rand_sleep(0.1, 0.3, args.fast)
        eprint()
        eprint(f"{DIM}>>> Starting emerge... (Ctrl+C to stop){RESET}")
        eprint()

        while True:
            i += 1
            pkg = selected[(i - 1) % len(selected)]
            display_total = "∞" if infinite else str(total)
            # Show a clear banner line so the screen always has strong "compile" context
            cols, rows = term_size()
            eprint(f"{BOLD}{BRIGHT_GREEN}{'':=^{max(10, cols - 1)}}{RESET}")
            print_status_line(i, display_total, pkg, "emerge")
            total_elapsed += emerge_package(i, display_total, pkg, args.fast)
            emerged += 1

            # In infinite mode, keep cycling forever; in finite mode, stop.
            if not infinite and i >= total:
                break
    except KeyboardInterrupt:
        # fall through to summary
        pass
    finally:
        # If we were in fullscreen, show a summary on the normal screen after exit.
        if use_fullscreen:
            exit_fullscreen()

    # Summary (printed on normal screen)
    eprint()
    eprint(hr("═"))
    eprint(f"{BRIGHT_GREEN}{BOLD} >>> Jobs complete.{RESET}")
    eprint(f"{BRIGHT_GREEN} >>> regenerating /etc/ld.so.cache...{RESET}")
    rand_sleep(0.03, 0.1, args.fast)
    eprint()
    eprint(f" * {BOLD}GNU info directory index is up-to-date.{RESET}")
    eprint(f" * {BOLD}After world updates, it is important to remove obsolete packages with:{RESET}")
    eprint(f" *   emerge --ask --depclean")
    eprint()
    avg = timedelta(seconds=int(total_elapsed / max(1, emerged)))
    eprint(f" {BOLD}Packages emerged:{RESET} {emerged}    {BOLD}Time:{RESET} {timedelta(seconds=int(total_elapsed))} (simulated)    "
          f"{BOLD}Avg:{RESET} {avg} / pkg")
    eprint(hr("═"))
    eprint(f"{BRIGHT_GREEN}{BOLD}All done.{RESET} {DIM}Tip: compile --fast | compile -n 10 --once | compile --no-fullscreen{RESET}")
    eprint()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print(f"\n{RED}^C{RESET}  emerge interrupted. The Gentoo gods are displeased.")
        raise SystemExit(130)
