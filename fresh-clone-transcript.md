# Fresh-clone reproduction transcript

Method: the pack was copied to a clean directory (`/tmp/fresh-pack`,
no `.git`, no caches) and the commands below were run there with
Python 3.12 (standard library only). The inventory step reads a
postfiatd checkout at the pinned commit
`0085a1ff885d6a446369cf73a4430f75af22be55`; CI performs the same steps
from a fresh depth-1 fetch of `https://github.com/postfiatorg/postfiatd.git`
at that exact SHA.

```sh
cp -r <pack> /tmp/fresh-pack
cd /tmp/fresh-pack
python3 scripts/harness.py > /tmp/fresh-harness.log; echo exit=$?
# exit=0
diff outputs/harness.log /tmp/fresh-harness.log; echo exit=$?
# exit=0  (byte-identical)
tail -1 /tmp/fresh-harness.log
# SUMMARY pass=182 fail=0 untestable=4
python3 scripts/inventory.py <postfiatd-at-0085a1f> > /tmp/fresh-inventory.log; echo exit=$?
# exit=0
diff outputs/inventory.log /tmp/fresh-inventory.log; echo exit=$?
# exit=0  (byte-identical)
python3 scripts/verify_digests.py; echo exit=$?
# exit=0  (all SHA256SUMS entries OK; PRIMARY_DIGEST printed in full)
sha256sum outputs/harness.log outputs/inventory.log
```

SHA-256 of the committed evidence outputs (full 64-char hex):

```
67362758532e133eded868a09d2461ac66fd3d6d4141a716cb4210bea9a87900  outputs/harness.log
861e1f187339dc81193a72716c09785b81c5890a9c131999264bfba3de42387d  outputs/inventory.log
```

Primary digest definition: SHA-256 of the `SHA256SUMS` file itself,
recorded in `manifest.json` and printed by
`python3 scripts/verify_digests.py`. It is deliberately not embedded
in this transcript, since this file is itself covered by `SHA256SUMS`.
