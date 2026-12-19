# stateless-mcp-skills-gateway

[![CI](https://github.com/nazaa-arch/stateless-mcp-skills-gateway/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/stateless-mcp-skills-gateway/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

Gateway **Stateless MCP & Agent Skills** (**Python + TypeScript / Next.js**) yang mengimplementasikan pola **Progressive Disclosure** (Agentic AI Foundation / AAIF) untuk mengatasi *tool bloat* pada prompt LLM dengan memuat instruksi `SKILL.md` dan skema JSON MCP secara dinamis sesuai konteks.

## Fitur Utama

- **Arsitektur 3-Tahap AAIF**:
  - **Tahap 0 (`discover_catalog`)**: Mengirim indeks ringkas nama + deskripsi singkat dengan jejak token minimal.
  - **Tahap 1 (`route_context`)**: Memilih hanya *top-K* skill & tool MCP yang relevan terhadap kueri pengguna dan menghitung penghematan token secara presisi.
  - **Tahap 2 (`hydrate_skill`, `hydrate_tool_schema`)**: Memuat penuh isi `SKILL.md` dan `inputSchema` secara *stateless* hanya saat dibutuhkan.
- **Stateless MCP Server (stdio JSON-RPC 2.0)**: Siap dihubungkan sebagai *meta-gateway* di depan puluhan/ratusan tools MCP.
- **Next.js Inspector UI (`web/`)**: Menampilkan metrik *baseline tokens* vs *disclosed tokens* dan daftar tool aktif.

## Instalasi

```bash
git clone https://github.com/nazaa-arch/stateless-mcp-skills-gateway.git
cd stateless-mcp-skills-gateway
```

## Contoh Penggunaan

```bash
# Simulasikan progressive disclosure dan simpan laporan untuk UI Next.js
python -m gateway.cli route --query "audit kepatuhan uu pdp pada dataset csv" --skills-dir ./skills --tools-json ./tools.json --out web/public/route-report.json

# Jalankan server MCP gateway stateless
python -m gateway.cli serve --skills-dir ./skills --tools-json ./tools.json

# Jalankan unit tests
python -m unittest discover -s tests -v
```

## Lisensi

MIT License — lihat [LICENSE](LICENSE).
