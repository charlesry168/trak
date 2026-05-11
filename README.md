# trak

Minimal CLI time tracker. Single Python file, no database server, works offline. Data stored in `~/.trak/log.json`.

## Install

```bash
# Clone and use directly
git clone https://github.com/charlesry168/trak
chmod +x trak/trak.py
ln -s $(pwd)/trak/trak.py ~/.local/bin/trak
```

## Usage

```bash
trak start myproject            # start timer
trak start myproject working on auth   # with note
trak stop                       # stop timer, log entry
trak status                     # see what's running

trak log                        # full log
trak log --today                # today only
trak log --week                 # last 7 days
trak log --project myproject    # filter by project

trak summary                    # time per project (all time)
trak summary --today            # today
trak summary --week             # last 7 days

trak delete --last              # remove last entry
```

## Output

```
$ trak summary --week

Time summary — this week
----------------------------------------
  backend              4h 20m      52.0%  ██████████
  frontend             2h 15m      27.0%  █████
  meetings             1h 25m      17.0%  ███
  docs                 0m 30s       0.1%
----------------------------------------
  TOTAL                8h 00m
```

## Config

Set `TRAK_DIR` to override the data directory (default: `~/.trak`).
