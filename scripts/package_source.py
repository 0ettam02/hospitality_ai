"""Create a portable, deterministic source archive using a list of permitted paths."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "hospitality-ai-os"
ROOT_FILES = (
    ".dockerignore", ".editorconfig", ".env.example", ".gitignore", ".python-version",
    "AGENTS.md", "CHANGELOG.md", "Makefile", "README.md", "SECURITY.md", "THIRD_PARTY_NOTICES.md",
    "alembic.ini", "docker-compose.yml", "pyproject.toml", ".github/workflows/ci.yml",
    "apps/web/.prettierignore", "apps/web/components.json", "apps/web/package.json",
    "apps/web/tsconfig.json", "apps/web/playwright.config.ts", "apps/web/next.config.mjs",
    "apps/web/postcss.config.mjs", "apps/web/eslint.config.mjs",
)
PATTERNS = [
    "apps/api/app/**/*.py", "apps/api/tests/*.py", "apps/api/alembic/**/*.py",
    "apps/api/alembic/versions/*.sql", "apps/api/alembic/*.mako",
    "apps/web/app/*.tsx", "apps/web/app/*.css", "apps/web/components/**/*.tsx",
    "apps/web/lib/*.ts", "apps/web/lib/*.tsx", "apps/web/tests/*.mts", "apps/web/tests/*.ts",
    "docs/*.md", "scripts/*.py", "scripts/*.sh", "infrastructure/*.Dockerfile", "infrastructure/*.yml",
]


def sources():
    files = {ROOT / f for f in ROOT_FILES}
    files.update(p for pattern in PATTERNS for p in ROOT.glob(pattern))
    for name in ("uv.lock", "apps/web/package-lock.json"):
        if (ROOT / name).is_file():
            files.add(ROOT / name)
    for path in sorted(files):
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"File mancante o symlink non ammesso: {path.name}")
        relative = path.relative_to(ROOT)
        if any(part in {"data", "private", "personal", "datasets", "node_modules"} for part in relative.parts):
            raise ValueError("Percorso riservato")
        yield relative, path.read_bytes()


def package():
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    archive = output / (NAME + ".zip")
    with ZipFile(archive, "w") as bundle:
        for path, content in sources():
            entry = ZipInfo(f"{NAME}/{path.as_posix()}")
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, content, compress_type=ZIP_DEFLATED)
    with ZipFile(archive) as bundle:
        if bundle.testzip() is not None:
            raise ValueError("Archivio danneggiato")
        print(f"{archive.name} · {len(bundle.namelist())} file")
    digest = sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n")
    print(digest)


if __name__ == "__main__":
    package()
