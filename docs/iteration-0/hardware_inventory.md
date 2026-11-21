# Hardware-Inventur (Stand 2026-11-20, nur lesende Befehle)

- [FAKT] CPU: Intel Core i9-11900F, 16 Threads, VT-x vorhanden (`lscpu`), `/dev/kvm` existiert (ACL gesetzt)
- [FAKT] RAM: 31 GiB (27 GiB verfügbar), Swap 32 GiB
- [FAKT] Disk: NVMe 1,8 TB, 29 GB belegt, `/` ext-FS, 1,7 TB frei
- [FAKT] GPU: NVIDIA GeForce RTX 3080, **10 GiB VRAM**, Treiber 550.163.01 (Debian-Paket `nvidia-driver`), CUDA 12.4 laut nvidia-smi; GPU treibt vermutlich auch das Display (376 MiB belegt)
- [FAKT] OS: Debian 13 (trixie), Kernel 6.12.117+deb13-amd64
- [FAKT] Installiert: qemu-system-x86 10.0.13, libvirt-daemon-system 11.3.0, virt-install
- [FAKT] Nicht vorhanden: docker, podman, ollama, gh
- [OFFEN] IOMMU/VFIO-Gruppen (GPU-Passthrough) nicht geprüft; User `hb` nicht in Gruppen `kvm`/`libvirt`
