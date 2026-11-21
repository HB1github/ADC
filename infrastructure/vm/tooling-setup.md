# Tooling-Setup in der VM (reproduzierbar, WP4)

Stand 2026-11-21. Alles nur in der VM (`~/venv-adc`, `~/adc-wp4/tools`), kein globales pip, Host unveraendert.

## Beobachtung zum Egress
Die VM erreicht entgegen der Allowlist-Annahme pypi.org, registry.npmjs.org, github.com, deb.debian.org und example.com (HTTP 200 per `curl`). Die Allowlist (10.0.2.2:11434) ist netzseitig nicht erzwungen (nur per `egress-check.sh` beobachtet). Es wurde nichts geaendert; Pakete wurden trotzdem ueber den Host-Weg beschafft. `cargo deny`/`cargo audit` greifen selbst auf crates.io/GitHub zu (Advisory-DB, Index): als Befund an Hakan, ggf. Firewall-Regel (H4/H6).

## Beschaffung auf dem Host (frisches Verzeichnis im Scratchpad)
Host hat weder pip noch npm. Bootstrap: pip-Wheel per PyPI-JSON-API laden (SHA256 gegen PyPI geprueft), dann
```
PYTHONPATH=pip-26.3-py3-none-any.whl python3 -m pip download -d wheels ruff pytest pip-audit pip setuptools wheel jsonschema pyyaml
```
Node 20.19.2 (gleiche Version wie VM) und gitleaks 8.30.1 von nodejs.org/GitHub Releases, gegen `SHASUMS256.txt` bzw. `checksums.txt` geprueft. mmdc:
```
PUPPETEER_SKIP_DOWNLOAD=1 npm install --ignore-scripts --no-audit --no-fund @mermaid-js/mermaid-cli   # Host-Node, leeres Verzeichnis
tar czf mmdc-npm.tgz package.json package-lock.json node_modules
```
Repo: `git bundle create adc.bundle --all` im Host-Repo (nur Verlauf; `.env` ist nicht enthalten, `git log --all --name-only | grep -i env` leer).

## Transfer und Installation in der VM (offline)
```
scp -r wheels pip-26.3-py3-none-any.whl mmdc-npm.tgz adc.bundle gitleaks_8.30.1_linux_x64.tar.gz deb@VM:adc-wp4/dl/
cd ~/adc-wp4/dl && sha256sum -c ...                       # Pruefsummen unten
python3 -m venv --without-pip ~/venv-adc                   # python3-venv/ensurepip fehlt in der VM
PYTHONPATH=$PWD/pip-26.3-py3-none-any.whl python3 -m pip --python ~/venv-adc/bin/python install --no-index --find-links wheels pip ruff pytest pip-audit jsonschema pyyaml
mkdir -p ~/adc-wp4/tools/{gitleaks,mmdc}
tar xzf gitleaks_8.30.1_linux_x64.tar.gz -C ~/adc-wp4/tools/gitleaks
tar xzf mmdc-npm.tgz -C ~/adc-wp4/tools/mmdc
git clone dl/adc.bundle ~/adc-wp4/repo && cd ~/adc-wp4/repo && git checkout iteration-2
```
Chromium fuer mmdc ist in der VM vorhanden (`/usr/bin/chromium` 156.0.8078.79), kein Puppeteer-Download. Konfiguration `~/adc-wp4/mm/pptr.json`:
`{"executablePath":"/usr/bin/chromium","args":["--no-sandbox","--disable-gpu"]}`

## Ausfuehrung der Gates
```
cd ~/adc-wp4/repo; export PATH=~/venv-adc/bin:~/.cargo/bin:$PWD/target/debug:$PATH
ruff check services/linear-bridge tests infrastructure/vm
pytest -q services/linear-bridge tests/schema
python3 infrastructure/vm/test_audited_run.py            # braucht adc-core im PATH (cargo build)
~/adc-wp4/tools/gitleaks/gitleaks git --redact --config .gitleaks.toml .
PUPPETEER_SKIP_DOWNLOAD=1 ~/adc-wp4/tools/mmdc/node_modules/.bin/mmdc -p ~/adc-wp4/mm/pptr.json -i ARCHITECTURE.md -o ~/adc-wp4/mm/arch.md -e svg
cargo fmt --check; cargo clippy --workspace --all-targets -- -D warnings; cargo test --workspace; cargo deny check; cargo audit
```
pip-audit braucht Netz (PyPI/OSV) und ein venv (ensurepip fehlt): in der VM nicht ausgefuehrt. Ersatz auf dem Host: `pip freeze` aus `~/venv-adc` ins Host-Scratchpad kopieren, dort `pip-audit -r req-freeze.txt --no-deps --disable-pip`.

## Pruefsummen (SHA256)
| Artefakt | SHA256 |
|---|---|
| mmdc-npm.tgz (selbst erzeugt, 261 Pakete; Einzel-Integrity in package-lock.json, sha256 b701ee6d73a25d52a3425d3ac54d5d679225c311c4228cb4b071dae25970989d) | feeaf2ca1da973a33c473dfc46641e477aa0925d55a22f48405c3b72289a51c5 |
| node-v20.19.2-linux-x64.tar.xz (nur Host, fuer npm) | cbe59620b21732313774df4428586f7222a84af29e556f848abf624ba41caf90 |
| gitleaks_8.30.1_linux_x64.tar.gz | 551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb |
| adc.bundle (Stand 56fedfc, kurzlebig) | a0c5cd0c1a9562e55a8ecac604e707d3ffe0703aa8739c0bbff7c2ed7e848fc6 |
| attrs-26.1.0-py3-none-any.whl | c647aa4a12dfbad9333ca4e71fe62ddc36f4e63b2d260a37a8b83d2f043ac309 |
| boolean_py-5.0-py3-none-any.whl | ef28a70bd43115208441b53a045d1549e2f0ec6e3d08a9d142cbc41c1938e8d9 |
| cachecontrol-0.15.0-py3-none-any.whl | 10b7ab4387355ad9361d5b89bc0f6758e48099017be173241c4e0f20d9e1dad2 |
| certifi-2026.11.20-py3-none-any.whl | 7422df25243767b9877031a2248cb14d09ddac9beee846f4cef3d5c9191d488f |
| charset_normalizer-3.5.2-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | 7218e8f32b0956cfcd048fd42d9d5779809745ca1d86113ca56f66e7ae1549c4 |
| cyclonedx_python_lib-11.12.0-py3-none-any.whl | 0e807521a921a5c3cb8ce1153f8a61d29eedfe76a46aac2796b7c6b573391a54 |
| defusedxml-0.7.1-py2.py3-none-any.whl | a352e7e428770286cc899e2542b6cdaedb2b4953ff269a210103ec58f6198a61 |
| filelock-4.2.12-py3-none-any.whl | 21decfec02f116ed4c954433cdb31f28c3b346b784543177b6d7059da2702ee9 |
| idna-3.20-py3-none-any.whl | ab7ae7122974553370f0bdb919e1a960b2cd1bc1ef0276416d896db81c14582c |
| iniconfig-2.3.1-py3-none-any.whl | 9121e2c1fdb355232495be3194c8dfe87ccc2d5dee45947b78e68f499790d7a7 |
| jsonschema-4.26.0-py3-none-any.whl | d489f15263b8d200f8387e64b4c3a75f06629559fb73deb8fdfb525f2dab50ce |
| jsonschema_specifications-2025.9.1-py3-none-any.whl | 98802fee3a11ee76ecaca44429fda8a41bff98b00a0f2838151b113f210cc6fe |
| license_expression-30.4.4-py3-none-any.whl | 421788fdcadb41f049d2dc934ce666626265aeccefddd25e162a26f23bcbf8a4 |
| markdown_it_py-4.3.0-py3-none-any.whl | 7aa1511a46c39138de78d9eba92ce47e63124d8003fc98b3a351909e04239efa |
| mdurl-0.1.2-py3-none-any.whl | 84008a41e51615a49fc9966191ff91509e3c40b939176e643fd50a5c2196b8f8 |
| msgpack-1.2.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | 7fabd415c41e62006c6641fcdf5b3e866f581c4e11c58328c0d0f69584b9577d |
| packageurl_python-0.17.6-py3-none-any.whl | 31a85c2717bc41dd818f3c62908685ff9eebcb68588213745b14a6ee9e7df7c9 |
| packaging-26.3-py3-none-any.whl | d7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c |
| pip-26.3-py3-none-any.whl | f3b60b20ffaadd4415ed7957212a38ac63fa4c5fa375bd0f4a797777940fad13 |
| pip_api-0.0.35-py3-none-any.whl | 66990d0da25378555cbb538db79384bab92d4617c6350dfd7a2126ba2a3a9894 |
| pip_audit-2.10.1-py3-none-any.whl | 99ef3f600a317c1945f1e89e227ef26e1c2d618429b8bd3fa6f4f7c440c4611a |
| pip_requirements_parser-32.0.1-py3-none-any.whl | 4659bc2a667783e7a15d190f6fccf8b2486685b6dba4c19c3876314769c57526 |
| platformdirs-4.14.8-py3-none-any.whl | 1e34af590de4d978631b751eb2202f2fee4497537a17c1720b12fcf57b331392 |
| pluggy-1.7.0-py3-none-any.whl | 7dd7b0d8832ba3cb632c306926ded123429211b83641b35dc5c41ad2d34f9bec |
| pygments-2.21.0-py3-none-any.whl | 2363c69b61c4a97c838da3b130dcd6468f4848992b21a82f2a63ec34377137d9 |
| pyparsing-3.3.3-py3-none-any.whl | ece8c00a69cf01b45d0b1dedabb469c90d8caf996d4fda40f147627a122849a4 |
| py_serializable-2.2.0-py3-none-any.whl | 2cce775abc5aac12115f9ff572a145c7276d04a770090334bd4e51ed9c782415 |
| pytest-9.2.0-py3-none-any.whl | 07acdcf88ec174f907dc01af70bf52d49b014bbab03faeeade31c96b18c2e588 |
| pyyaml-6.0.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | 50588147ab2c6a59b5f990a4905db80899a6c2bd197e046a6201f1e67587e794 |
| referencing-0.37.0-py3-none-any.whl | 381329a9f99628c9069361716891d34ad94af76e461dcb0335825aecc7692231 |
| requests-2.34.2-py3-none-any.whl | 2a0d60c172f83ac6ab31e4554906c0f3b3588d37b5cb939b1c061f4907e278e0 |
| rich-15.0.0-py3-none-any.whl | 33bd4ef74232fb73fe9279a257718407f169c09b78a87ad3d296f548e27de0bb |
| rpds_py-2026.9.1-cp313-cp313-manylinux_2_17_x86_64.manylinux2014_x86_64.whl | 7868b85224291c6cb6759f9b5adb9745f486d226f62b16a614dd5a2a5ab2b35b |
| ruff-0.17.6-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl | aa3b08254a732acba246891089a152c47c5733dc36b8ecb76ce8602f8326e5e4 |
| setuptools-84.2.1-py3-none-any.whl | ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2 |
| sortedcontainers-2.4.0-py2.py3-none-any.whl | a163dcaede0f1c021485e957a39245190e74249897e2ae4b2aa38595db237ee0 |
| tomli-2.5.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | 5d8bac3d603c97e6854424e5b2b5b741bdbde387e09f162fb0446812b4a8362b |
| tomli_w-1.2.0-py3-none-any.whl | 188306098d013b691fcadc011abd66727d3c414c571bb01b1a174ba8c983cf90 |
| urllib3-2.8.0-py3-none-any.whl | 0cf3cae568d36aa9576b28dfb35f11328f1cb974ca7647d9475ebb86c75ac6e3 |
| wheel-0.48.0-py3-none-any.whl | 3217dcc807155e45db462d7ef2431f5ddda0d7273b700d05a67b271ceb1287ab |
