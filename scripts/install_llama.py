import hashlib,json,shutil,tarfile,tempfile
from pathlib import Path
from urllib.request import urlopen

rows=json.loads(Path("/tmp/llama-release.json").read_bytes())
with tempfile.TemporaryDirectory() as temp:
    for row in rows:
        downloaded=Path(temp)/row["name"]
        with urlopen(row["url"],timeout=180) as source, downloaded.open("wb") as out:
            shutil.copyfileobj(source,out)
        with downloaded.open("rb") as stream:
            assert hashlib.file_digest(stream,"sha256").hexdigest()==row["sha256"]
        assert downloaded.stat().st_size==row["bytes"]
        with tarfile.open(downloaded,"r:gz") as archive:
            archive.extractall(temp,filter="data")
    target=Path("/opt/llama/lib")
    target.mkdir(parents=True)
    for candidate in Path(temp).rglob("*"):
        if candidate.name=="llama-server" or candidate.is_file() and ".so" in candidate.name:
            dest=target/candidate.name
            if not dest.exists():
                shutil.copy2(candidate,dest)
    assert (target/"llama-server").is_file()
bin_path=Path("/opt/llama/bin")
bin_path.mkdir()
entry=bin_path/"llama-server"
entry.write_text('#!/bin/sh\nexport LD_LIBRARY_PATH="/opt/llama/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"\nexec /opt/llama/lib/llama-server "$@"\n')
entry.chmod(0o755)
