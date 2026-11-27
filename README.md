# Lulu's World

Two little browser games starring Lulu, an apricot toy poodle.

- **Fetch the Ball**: flick the ball to Lulu, judging distance, position and wind.
- **Treat Drop**: cut the ropes to drop the treat into Lulu's mouth. Every level is generated fresh and checked by simulation to be winnable.

Play: https://darth2499.github.io/lulus-world/ (installable on iPhone via Share → Add to Home Screen; works offline after the first open).

## Files

- `poodle-fetch.html`: the whole game (source).
- `build.py`: builds the installable offline app into `docs/` (served by GitHub Pages).

## Update the site

```bash
python3 build.py
git add -A && git commit -m "Update game" && git push
```

Installed copies show "New version ready · tap to update" the next time they open online.
