import sys, pyperclip, textwrap, re, os, subprocess, time, wcwidth
import numpy as np
from tabulate import tabulate
from datetime import datetime
from math import pow
from pathlib import Path
from collections import defaultdict, Counter
from colorama import init, Fore, Back, Style

# Dictionary to track MVP counts (global and per episode)
mvp_counts = defaultdict(int)
mvp_by_episode = defaultdict(list)
contents, arcnames = [], []

styled_matches = []
curr_title = None
current_season = None

pillars = {
    "Angel Beats!": {
        "- Season 1": {
            "Worldbuilding": "\033[38;2;255;77;98m",
            "Humour": "\033[38;2;255;250;102m",  # shallow+comedy
            "Non-Plot": "\033[38;2;255;250;102m",  # shallow+comedy
            "Characters": "\033[38;2;255;250;102m",  # shallow+comedy
            "Dialogue": "\033[38;2;125;206;217m"
        }
    },
    "Akashic Records of Bastard Magic Instructor": {
        "- Season 1": {
            "Main": "\033[38;2;211;44;31m",
            "Story / Plot": "\033[38;2;255;129;119m",  # shallow+poop
            "Characters": "\033[38;2;255;129;119m",    # shallow+unenjoyable
            "Humour": "\033[38;2;255;250;102m"    # shallow+comedy
        }
    },
    "BlueLock": {
        "- Season 1": {
            "Main": "\033[38;2;255;129;119m",
            "Characters": "\033[38;2;255;129;119m",  # shallow+peak
            "Dialogue": "\033[38;2;255;129;119m"   # shallow+poop
        },
        "- Season 2": {
            "Visuals": "\033[38;2;123;109;216m"    # meaning+unenjoyable
        }
    },
    "Daily Lives": {
        "- Season 1": {
            "Main": "\033[38;2;255;250;102m"       # shallow+comedy (33m)
        }
    },
    "Dandadan": {
        "- Season 1": {
            "Main": "\033[38;2;255;129;119m",      # shallow+peak
            "Fan-service": "\033[38;2;255;129;119m",  # shallow+peak
            "Humour": "\033[38;2;255;129;119m"     # shallow+mid
        }
    },
    "Heaven's Design Team":{
        "- Season 1": {
            "Humour": "\033[38;2;255;250;102m",
            "Characters": "\033[38;2;255;250;102m",
            "Enjoyment": "\033[38;2;255;250;102m"
        }
    },
    "The Wrong Way to Use Healing Magic": {
        "- Season 1": {
            "Main": "\033[38;2;255;129;119m",      # shallow+mid (34m)
            "Visuals": "\033[38;2;255;250;102m"    # shallow+comedy (33m)
        }
    },
    "In/Spectre": {
        "- Season 1": {
            "Story / Plot": "\033[38;2;255;129;119m"  # shallow+mid (34m)
        }
    },
    "Mato Seihei no Slave": {
        "- Season 1": {
            "Fan-service": "\033[38;2;255;129;119m"  # shallow+peak
        }
    },
    "Metallic Rouge": {
        "- Season 1": {
            "Humour": "\033[38;2;255;129;119m",      # shallow+peak
            "Fan-service": "\033[38;2;255;129;119m",  # shallow+peak
            "Worldbuilding": "\033[38;2;255;129;119m",  # shallow+mid (34m)
            "Main": "\033[38;2;123;109;216m",        # meaning+peak (92m)
            "Enjoyment": "\033[38;2;123;109;216m"    # meaning+enjoyable (32m)
        }
    },
    "Next Senki Ehrgeiz": {
        "- Season 1": {
            "Worldbuilding": "\033[38;2;255;129;119m",  # shallow+mid (34m)
            "Visuals": "\033[38;2;123;109;216m",        # meaning+enjoyable (32m)
            "Enjoyment": "\033[38;2;2;188;63m"          # slow+enjoyable (95m)
        }
    },
    "Nabari no Ou": {
        "- Season 1": {
            "Worldbuilding": "\033[38;2;255;129;119m",  # shallow+mid (34m)
            "Dialogue": "\033[38;2;255;250;102m",      # shallow+comedy (33m)
            "Visuals": "\033[38;2;123;109;216m",        # meaning+unenjoyable (90m)
            "Story / Plot": "\033[38;2;2;188;63m"   # meaning+mid (35m)
        }
    },
    "I May Be A Guild Receptionist... [DROPPED]": {
        "- Season 1": {
            "Main": "\033[38;2;255;129;119m",          # shallow+unenjoyable (96m)
            "Story / Plot": "\033[38;2;255;129;119m",  # shallow+unenjoyable (96m)
            "Fan-service": "\033[38;2;255;129;119m",   # shallow+unenjoyable (96m)
            "Characters": "\033[38;2;255;129;119m"     # shallow+poop (30m)
        }
    },
    "Spice and Wolf": {
        "- Season 1": {
            "Worldbuilding": "\033[38;2;123;109;216m",  # meaning+peak (92m)
            "Main": "\033[38;2;2;188;63m",              # slow+enjoyable (95m)
            "Humour": "\033[38;2;2;188;63m"             # slow+enjoyable (95m)
        },
        "- Season 2": {
            "Non-Plot": "\033[38;2;255;129;119m",       # shallow+unenjoyable (96m)
            "Visuals": "\033[38;2;123;109;216m"         # meaning+peak (92m)
        },
        "- Season 3": {
            "Enjoyment": "\033[38;2;123;109;216m",      # meaning+mid (34m)
            "Humour": "\033[38;2;255;250;102m",         # comedy+unenjoyable (90m)
            "Visuals": "\033[38;2;255;250;102m"         # shallow+comedy (33m)
        }
    },
    "Takt op.Destiny": {
        "- Season 1": {
            "Main": "\033[38;2;255;129;119m",
            "Enjoyment": "\033[38;2;255;129;119m",
            "Non-Plot": "\033[38;2;255;129;119m"
        }
    },
    "The Melancholy of Haruhi Suzumiya": {
        "- Season 1": {
            "Characters": "\033[38;2;255;250;102m",     # shallow+comedy (93m)
            "Story / Plot": "\033[38;2;2;188;63m"       # slow+enjoyable (95m)
        },
        "- Season 2": {
            "Non-Plot": "\033[38;2;255;129;119m",       # shallow+peak
            "Characters": "\033[38;2;255;250;102m",     # shallow+comedy (93m)
            "Story / Plot": "\033[38;2;2;188;63m"    # meaning+mid (35m)
        },
        "- Movie 1": {
            "Visuals": "\033[38;2;123;109;216m",        # meaning+peak (92m)
            "Fan-service": "\033[38;2;255;129;119m",   # shallow+unenjoyable (96m)
            "Story / Plot": "\033[38;2;2;188;63m"       # slow+enjoyable (95m)
        }
    },
    "Vampire Dies In No Time": {
        "- Season 1": {
            "Enjoyment": "\033[38;2;255;250;102m",      # shallow+comedy (93m)
            "Main": "\033[38;2;255;250;102m",          # shallow+comedy (33m)
            "Humour": "\033[38;2;255;250;102m",
            "Dialogue": "\033[38;2;125;206;217m"
        }
    },
    "Vatican Miracle Examiners": {
        "- Season 1": {
            "Non-Plot": "\033[38;2;255;129;119m",       # shallow+unenjoyable (96m)
            "Humour": "\033[38;2;255;250;102m",         # shallow+comedy (93m)
            "Main": "\033[38;2;255;129;119m",          # shallow+poop (30m)
            "Story / Plot": "\033[38;2;255;129;119m",   # shallow+poop (30m)
            "Characters": "\033[38;2;255;129;119m"      # shallow+poop (30m)
        }
    },
    "Wistoria: Wand and Sword": {
        "- Season 1": {
            "Visuals": "\033[38;2;255;129;119m",
            "Worldbuilding": "\033[38;2;255;129;119m",  # shallow+peak
            "Main": "\033[38;2;255;129;119m",          # shallow+unenjoyable (96m)
            "Story / Plot": "\033[38;2;255;129;119m",   # shallow+unenjoyable (96m)
            "Non-Plot": "\033[38;2;255;129;119m",       # shallow+unenjoyable (96m)
            "Characters": "\033[38;2;211;34;72m",
            "Dialogue": "\033[38;2;255;129;119m"        # shallow+poop (30m)
        }
    },
    "Isekai Shikkaku [DROPPED]": {
        "- Season 1": {
            "Characters": "\033[38;2;255;129;119m",     # shallow+poop (30m)
            "Main": "\033[38;2;255;250;102m",          # shallow+comedy (91m)
            "Humour": "\033[38;2;255;107;10m",
            "Dialogue": "\033[38;2;255;250;102m",      # shallow+comedy (91m)
            "Enjoyment": "\033[38;2;255;250;102m"      # shallow+comedy (91m)
        }
    }
}

reset = "\033[0m"

subset_codes = [
"\033[38;2;255;129;119m", #shallow+...
"\033[38;2;255;250;102m", #shallow+...(comedy)
"\033[38;2;123;109;216m", #meaning+...
"\033[38;2;125;206;217m", #meaning+(comedy)
"\033[38;2;2;188;63m"] #slow+...

def format_words(words):
    formatted_pieces = []
    # 1. Count each word
    counts = Counter(words)
    # 2. Get unique words in original order
    unique_words = list(dict.fromkeys(words))
    # 3. Build formatted pieces
    for w in unique_words:
        if w == 'None':
            continue
        if counts[w] > 1:
            formatted_pieces = [f"{w} [x{counts[w]}"]
    # 4. Join and print
    if formatted_pieces != []:
        result = ", ".join(formatted_pieces)
        return result
    else:
        return 'None.'

def sanitize(s: str) -> str:
    """Strip characters Windows does not allow in naming folders, and collapse whitespace."""
    s = re.sub(r'[\"/:]+', '-', s)
    return re.sub(r'\s+', ' ', s).strip()

def parse_mapping(lines):
    # Parse the inputted list into a usable dictionary.
    mapping = {}
    pattern = re.compile(r'OST\s+(\d+(?:\.\d+)?)\s*:\s*(.+?)\s*-\s*([\d.]+/\d+)')
    for ln in lines:
        m = pattern.match(ln)
        if not m:
            print(f"⚠️  Skipping bad line: {ln!r}", file=sys.stderr)
            continue
        if len(m.group(1)) >= 3:
            num = float(m.group(1))
        else:
            num = int(m.group(1))
        title = sanitize(m.group(2))
        rating = sanitize(m.group(3))
        mapping[num] = (title, rating)
    return mapping


def mode_solo(files, mapping):
    # For OST numbering to ignore folder names.
    files_sorted = sorted(files)
    map_items = list(mapping.items())  # insertion order

    if len(files_sorted) != len(map_items):
        print(f"⚠️  WARNING: {len(files_sorted)} files vs {len(map_items)} OST entries", file=sys.stderr)

    for f, (track, (title, rating)) in zip(files_sorted, map_items):
        ind = f.suffix.lower()  # “.flac” or “.mp3”
        rating = rating[:-3]
        if rating.endswith('5') and len(rating) < 4:
            rating += '0'
        if float(track).is_integer():
            new_name = f"[{rating}] {title}, #{track:02d}{ind}"
        else:
            new_name = f"[{rating}] {title}, #{track:.1f}{ind}"
        yield f, f.with_name(new_name)


def mode_coop(files, mapping):
    # Renaming ignores the OST numbers in the user's list, and instead renames files based on the numbers in their names (not .flac #). Specifically, whichever number
    # their name starts with.
    for f in files:
        m = re.match(r'^(\d+)', f.name)
        if not m:
            continue
        track = int(m.group(1))
        if track not in mapping:
            continue
        title, rating = mapping[track]
        ind = f.suffix.lower()  # “.flac” or “.mp3”
        rating = rating[:-3]
        if float(track).is_integer():
            new_name = f"[{rating}] {title}, #{track:02d}{ind}"
        else:
            new_name = f"[{rating}] {title}, #{track:.1f}{ind}"
        yield f, f.with_name(new_name)

def musicfilerenamer():
    roughpath = input('-> Path to your media folder: ')
    roughpaths = roughpath.split('\\')
    music_dir = Path("\\\\".join(roughpaths).strip())
    if not music_dir.is_dir():
        print("❌ That’s not a folder!", file=sys.stderr)
        sys.exit(1)

    print(
        "\nPick your mode:\n"
        "  [1] Solo Mission: ignore filenames, use OST‑list order & numbers\n"
        "  [2] Co‑op Replay: rename only files whose name already starts with the track‑number\n"
    )
    mode = input("Which mode? ").strip()
    if mode not in ('1', '2'):
        print("❌ Invalid choice.", file=sys.stderr)
        sys.exit(1)

    print("\n→ Paste your OST list (e.g. ’OST 3 : Title - 7.75/10’) then Ctrl‑D:\n")
    raw = sys.stdin.read().splitlines()
    track_map = parse_mapping(raw)
    if not track_map:
        print("❌ No valid OST entries parsed.", file=sys.stderr)
        sys.exit(1)

    files = [p for p in music_dir.iterdir() if p.suffix.lower() in ('.flac', '.mp3')]
    if not files:
        print("❌ No .flac or .mp3 files found in that folder.", file=sys.stderr)
        sys.exit(1)

    iterator = mode_solo(files, track_map) if mode == '1' else mode_coop(files, track_map)

    for old, new in iterator:
        if new.exists():
            print(f"🚫 Skipping (exists): {new.name}")
            continue
        print(f"✔ Renaming:\n    {old.name}\n → {new.name}")
        old.rename(new)

def format_count(plus, minus):
    if plus == 0 and minus == 0:
        return "/"
    elif plus == 0:
        return f"/{minus}"
    elif minus == 0:
        return f"{plus}/"
    else:
        return f"{plus}/{minus}"
categoriz = ["main", "sp", "np", "humor", "fs", "dia", "wb", "char", "vis", "sound", "enj"]
episodes = {}

def musicformatter(input_file, ind):
    # Track details section
    track_details = []
    i = 0
    with open(input_file, 'r', encoding="utf-8") as file:
        lines = [line.strip() for line in file.readlines()]
    print("Reading track details from file...")
    while i < len(lines) and lines[i] != '---':  # Use '---' as the separator
        if not lines[i]:  # Skip empty lines
            i += 1
            continue
        if ind == "y":
            track_number = lines[i]
            duration = lines[i+1]
            song_name = lines[i+2]
            artist_name = lines[i+3]
            track_details.append({
                "track_number": int(track_number),
                "duration": duration,
                "song_name": song_name,
                "artist_name": artist_name
            })
            i += 4
        elif ind == "s":
            track_number = lines[i]
            song_name = lines[i + 1]
            views = lines[i + 2]
            track_details.append({
                "track_number": int(track_number),
                "song_name": song_name,
                "views": views
            })
            i += 3
        elif ind == 'f':
            print("Reading Fandom track details from file...")
            print(lines)
            print(lines[i])
            parts = lines[i].strip().split('\t')
            print(parts)
            title = parts[1]
            track_details.append({"song_name": title.strip(), "track_number": int(parts[0].strip())})
            i += 1

    # Track ratings section
    print("Reading track ratings from file...")
    track_ratings = {}
    i += 1  # Skip the separator line
    while i < len(lines):
        if not lines[i]:  # Skip empty lines
            i += 1
            continue
        if " - " in lines[i]:  # Check if the line is in the correct format
            track_number, rating = lines[i].split(" - ")
            if rating == 'X':
                i+=1
                continue
            track_ratings[int(track_number)] = float(rating)
        i += 1

    # Ask which words to remove
    words_to_remove = input("Enter words to remove (separated by comma with spaces from both sides): ").strip().split(" , ")
    words_to_remove = [word.strip() for word in words_to_remove]  # Clean up whitespace
    if '01' in words_to_remove:
        maximilian = int(input('Number of songs: '))
        for i in range(maximilian):
            if i < 9:
                words_to_remove.append(f'0{i+1}')
            else:
                words_to_remove.append(f"{i+1}")
    if '1' in words_to_remove:
        maximilian = int(input('Number of songs: '))
        for i in range(maximilian):
            words_to_remove.append(f"{i + 1}")

    # Process and filter tracks
    print("\nOutput:")
    for track in track_details:
        track_number = track["track_number"]
        song_name = track["song_name"]
        for word in words_to_remove:
            song_name = song_name.replace(word, "").strip()
        rating = track_ratings.get(track_number, 5.5)  # Default to 5.5 if no rating exists
        if rating >= 7.0:
            print(f"OST {track_number} : {song_name} - {rating}/10")

        invalid_chars = [":", "|"]
        for char in invalid_chars:
            if char in song_name:
                print(f"Warning: Track {track['track_number']} ('{song_name}') contains invalid character '{char}'.")

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def display_reviews(reviews, headername):
    print("=" * 77)
    print("{:^78}".format(f"{headername}"))
    print("=" * 78)

    # Iterate over reviews and display each entry in a formatted way
    global target
    for title, status, rating in reviews:
        if title == "XXXXXXXXX":
            target = rating

    for title, status, rating in reviews:
        # Use section header formatting if applicable
        if title == "XXXXXXXXX":
            print("\033[51m" + "{:^78}".format(title) + "\033[0m")
            continue

        # Apply colour based on status:
        # Green for 'Average' ratings and red for dropped shows.
        if abs(float(rating) - float(target)) < 0.50:
            color_code = "\033[33m"  # Yellow for close shows
        elif float(rating) - float(target) <= -0.50:
            color_code = "\033[31m"
        elif float(rating) - float(target) >= 0.50:
            color_code = "\033[32m"  # Green text for better shows

        reset = "\033[0m"
        rating_str = f"{rating:.2f}" if rating is not None else ""
        print(f"{title:60} {status:10} {color_code}{rating_str:>5}{reset}")

    print("=" * 78)

def mvp_in_range(start, end):
    filtered_counts = defaultdict(int)
    for ep in range(start, end + 1):
        for name in mvp_by_episode.get(ep, []):
            filtered_counts[name] += 1
    alll = []
    for i, (name, count) in enumerate(sorted(filtered_counts.items(), key=lambda x: -x[1])):
        if i == 4:
            break
        alll.append(f"{name}: {count}")
    alll = ', '.join(alll)
    return f"MVPs of the arc: " + alll

def bingeability(bfactor):
    if 0.1 > bfactor:
        binge = f'Bingeability: No data'
    if 0.1 < bfactor <= 2.5:
        binge = f'Bingeability: None'
    elif 2.5 < bfactor < 3.5:
        binge = f'Bingeability: Low'
    elif 3.5 <= bfactor < 5:
        binge = f'Bingeability: Moderate'
    elif 8 > bfactor > 5:
        binge = f'Bingeability: High'
    elif bfactor > 8:
        binge = f'Bingeability: Infinite'
    return binge
def calculate_rewatchability_with_dates(newestwatch, currenddate, watches):
    # Extract scores and dates
    scores, dates = zip(*watches)
    dates = [datetime.strptime(d, "%d/%m/%Y") for d in dates]
    newdate = [datetime.strptime(d, "%d/%m/%Y") for d in currenddate]

    # **Direct Time-Based Penalties**
    time_gaps = [(newdate[0] - d).days for d in dates]
    time_penalties = [1 / (gap / 500) for gap in time_gaps]  # Adjust this factor if needed

    # **Compute diffs separately for each watch**
    diffs = [newestwatch - score for score in scores]
    weighted_diffs = [diff * penalty for diff, penalty in zip(diffs, time_penalties)]

    # **Adaptive Rewatch Weights (More Relaxed if Declining)**
    rewatch_weights = [
        pow(i, 0.5 if diff < 0 else 0.75) for i, diff in enumerate(diffs, start=1)
    ]

    # **Apply rewatch weights individually**
    exp_weighted_diffs = [wd * rw for wd, rw in zip(weighted_diffs, rewatch_weights)]
    # **Consistency Bonus**
    overall_stability = []
    overall_stability.append((pow(abs(diff), penalty) for diff, penalty in zip(diffs, time_penalties + [1])))
    a = np.average(list(overall_stability[0]))
    #        pow(abs(np.average(diffs)), 2)
    consistency_bonus = 0.18 * (len(scores) + 1) / pow(a, 1.5) if a > 0 else 0

    # **High-Score Bonus (Now Time-Weighted)**
    high_score_bonus = 0
    if any(score >= 8 for score in scores + (newestwatch,)):
        high_score_bonus = sum(
            (pow(3, s) / 27000) * penalty for s, penalty in zip(scores + (newestwatch,), time_penalties + [1]))
        high_score_bonus /= pow(len(scores) + 1, 0.5)
    if newestwatch < 8:
        high_score_bonus /= 2
    rfactor = (
                      sum(exp_weighted_diffs)
                      + consistency_bonus
                      + high_score_bonus
              )
    if rfactor <= -4:
        rewatchability = 'Rewatchability: None'
    elif -4 < rfactor <= -1:
        rewatchability = 'Rewatchability: Low'
    elif -1 < rfactor <= 1:
        rewatchability = 'Rewatchability: Moderate'
    elif 1 < rfactor <= 4:
        rewatchability = 'Rewatchability: High'
    elif 8 > rfactor >= 4:
        rewatchability = 'Rewatchability: Extremely High'
    elif rfactor >= 8:
        rewatchability = 'Rewatchability: Infinite'
    return rfactor, rewatchability

def extract_ratings_by_season(input_text):
    categories = [
        "Main", "Story / Plot", "Non-Plot", "Humor", "Fan-service Toleration",
        "Dialogue", "World-building", "Characters", "Visuals", "Sound", "Enjoyment"
    ]

    seasons = re.split(r"=== (Season|Movie) (\d+) ===", input_text)
    if seasons[0].strip() == '':
        seasons.remove(seasons[0])
    season_ratings = {}
    # thing = (len(seasons) / 3) - 1
    for i in range(0, len(seasons)-1, 3):
        season_number = None
        movie_number = None
        if seasons[i] == 'Season':
            season_number = int(seasons[i+1].strip())
        if seasons[i] == 'Movie':
            movie_number = int(seasons[i+1].strip())
        season_text = seasons[i + 2]
        ratings = []

        for category in categories:

            pattern = rf"{category}:\s*([\d.]+)\s*/\s*10"
            match = re.search(pattern, season_text, re.IGNORECASE)

            if match:
                rating = float(match.group(1))
                ratings.append(rating)
            else:
                ratings.append(None)
        if season_number != None:
            relevant = season_number
            indiana = "s"
        else:
            relevant = movie_number
            indiana = "m"
        season_ratings[f"{indiana}{relevant}"] = ratings

    return season_ratings

def unwinder(mode, show, table, installment_name=None):
    for section, rows in table.items():
        if mode != 0:
            print(table.keys())
            if section == show:
                for row in rows:
                    if installment_name and row.get('Installment') != installment_name:
                        continue  # Skip rows not matching the specified installment

                    # Existing processing logic for rows
                    processed_reviews = []
                    readablereview = []
                    readablemusic = []
                    for key, value in row.items():
                        if key == 'Review':
                            readablereview.append(value)
                        elif key == 'Music':
                            readablemusic.append(value)

                    # Process reviews
                    for review in readablereview:
                        parts = review.split('{')  # Split into parts
                        for i in range(len(parts)):
                            if not parts[i].startswith('{') and i != 0:
                                parts[i] = '{' + parts[i]
                        processed_reviews.append('\n'.join(parts))
                    readablereview = '\n'.join(processed_reviews)

                    # Process music
                    processed_music = []
                    for music in readablemusic:
                        music_parts = music.split(' OST') if 'OST' in music else [music]
                        for i in range(len(music_parts)):
                            if music_parts[i].startswith('N'):
                                break
                            if 'Ending' in music_parts[i]:
                                music_parts[i] = 'Ending' + music_parts[i].split('Ending')[-1]
                            elif music_parts[i].startswith('Op'):
                                continue
                            else:
                                music_parts[i] = 'OST' + music_parts[i]
                        processed_music.append('\n'.join(music_parts))
                    readablemusic = '\n'.join(processed_music)

                    # Return results for this row
                    return readablereview, readablemusic

                return "No matching section found.", None
        else:
            if section == show:
                print(f"Section: {section}")
                for row in rows:
                    print('******NEW ROW*******')
                    processed_reviews = []
                    readablereview = []
                    readableavgreview = """"""
                    readablemusic = []
                    for key, value in row.items():
                        if key == 'Installment' and value == 'Average':
                            # Keep track that this is an 'Average' installment
                            is_average = True
                        elif key == 'Review':
                            if row.get('Installment') == 'Average':
                                # Process the 'Average' review directly
                                readableavgreview = format_show_review(value)
                            else:
                                readablereview.append(value)
                        elif key == 'Music':
                            readablemusic.append(value)
                        else:
                            print(f"{key}: {value}")

                # Process Reviews
                    for review in readablereview:
                        parts = review.split('{')  # Split into parts
                        for i in range(len(parts)):
                            if not parts[i].startswith('{') and i != 0:
                                parts[i] = '{' + parts[i]  # Re-add missing curly braces
                        processed_reviews.append('\n'.join(parts))
                    readablereview = processed_reviews  # Update with processed reviews

                    # Process Music
                    processed_music = []
                    for music in readablemusic:
                        music_parts = music.split(' OST') if 'OST' in music else [music]
                        for i in range(len(music_parts)):
                            if music_parts[i].startswith('N'):
                                break
                            if 'Ending' in music_parts[i]:
                                music_parts[i] = 'Ending' + music_parts[i].split('Ending')[-1]
                            elif music_parts[i].startswith('Op'):
                                continue
                            else:
                                music_parts[i] = 'OST' + music_parts[i]

                        processed_music.append('\n'.join(music_parts))
                    readablemusic = processed_music  # Update with processed music
                    readableavgreview = format_show_review(readableavgreview)

                    # Print processed reviews and music
                    if row['Installment'] == 'Average':
                        print("Review: " + readableavgreview)
                    else:
                        print("Review: " + '\n'.join(readablereview))
                    print("Music: " + '\n'.join(readablemusic))

                print("\n---\n")

file_path = "C:\\Users\\Administrator\\OneDrive\\Radna površina\\Studije\\citanke\\Notes\\Anime\\Anime.txt"
with open(file_path, 'r', encoding='utf-8') as file:
    content = file.readlines()

def find_review(parsed_data, series_name, installment_name, header):
    series_data = parsed_data.get(series_name)
    if not series_data:
        return f"No series found with the name '{series_name}'."

    for row in series_data:
        if row.get('Installment') == installment_name:
            return row.get(f"{header}", "No review available for this installment.")

    return f"Installment '{installment_name}' not found for series '{series_name}'."

def find_shows_by_score(parsed_data, target_score, threshold):
    close_shows = []
    for series, rows in parsed_data.items():
        for row in rows:
            score_str = row.get('Score', '0').split('/')[0].strip()  # Get numeric part
            try:
                score, target_score = float(score_str), float(target_score)
                if len(rows) == 2 and row == rows[1]:
                    if abs(score - target_score) <= threshold:
                        close_shows.append((series, row['Installment'], score))
                elif len(rows) > 2:
                    if abs(score - target_score) <= threshold:
                        close_shows.append((series, row['Installment'], score))
            except ValueError:
                continue  # Skip rows where score isn't a valid number
    return close_shows

# Search Mode.
def search(query):
    OPAN = None
    query_parts = query.rsplit("; ", 2)  # Extract series name and installment
    # if len(query_parts) == 3 and query_parts[2] == "review":
    series_name, installment_name, header = query_parts[0], query_parts[1], query_parts[2]
    review = find_review(parsed_data, series_name, installment_name, header)
    if installment_name == 'Average' and header == "Review":
        readableavgreview = format_show_review(review)
        OPAN = (f"{readableavgreview}")
    elif header in ['Review', 'Music']:
        reviews, musics = unwinder(1, series_name, parsed_data, installment_name)
        if header == 'Review':
            OPAN = (f"{reviews}")
        elif header == 'Music':
            OPAN = (f"{musics}")
    else:
        OPAN = (f"{header} for {series_name} {installment_name}:\n{review}")
    return OPAN

def split_opan_by_season(opan_str):
    parts = re.split(r"^===\s*(.+?)\s*===$", opan_str, flags=re.MULTILINE)
    d = {}
    for i in range(1, len(parts), 2):
        season = parts[i].strip()
        text = parts[i+1]
        d[season] = text
    return d

def highlight_opan_for_title(opan_str, raw_matches, query_title):
    # Group by title and select the one matching query
    groups = group_matches_by_title(raw_matches)
    if query_title not in groups:
        raise ValueError(f"No matches found for title '{query_title}'")
    selected_matches = groups[query_title]

    matches_by_season = parse_matches(selected_matches)
    sections = split_opan_by_season(opan_str)
    out_lines = []

    for season, block in sections.items():
        out_lines.append(f"=== {season} ===")
        wanted = matches_by_season.get(season, set())
        for line in block.splitlines():
            m = re.match(r"^([^:]+):", line)
            if m and m.group(1).strip() in wanted:
                line = Back.BLACK + Fore.GREEN + line + Style.RESET_ALL
            out_lines.append(line)
        out_lines.append("")
    return "\n".join(out_lines)

def group_matches_by_title(raw_matches):
    groups = {}
    current_title = None
    header_re = re.compile(r"^\|\|\|\s*(.+?)\s*\|\|\|")
    for raw in raw_matches:
        # remove ANSI color codes once
        cleaned = re.sub(r'\x1b\[[\d;]*m', '', raw)

        # now split into real lines
        for line in cleaned.splitlines():
            line = line.strip()
            if not line:
                continue

            # 1) Is this a "||| Title |||" header?
            m = header_re.match(line)
            if m:
                current_title = m.group(1)
                groups[current_title] = []
                continue

            # 2) Skip the ===== underline
            if line.startswith("=") and line.endswith("="):
                continue

            # 3) Remove only signed delta suffixes (+1.0, -0.5, etc.)
            line = re.sub(r'\s[+-]\d+(?:\.\d+)?\.?$', '', line)

            # 4) Collect under the current title
            if current_title is not None:
                groups[current_title].append(line)

    return groups

def parse_matches(matches_list):
    by_season = {}
    current = None
    for line in matches_list:
        line = line.strip()
        if line.startswith("- "):
            current = line[2:].strip()
            by_season[current] = set()
        elif line.startswith("--") and current:
            cat = line[2:].split(":", 1)[0].strip()
            by_season[current].add(cat)
    return by_season

def clean_and_split_row(row):
    # Remove leading/trailing pipe and split
    return [col.strip() if col.strip() else ' ' for col in row.strip('|').split('|')]
    #if col.strip() else ' ': If col.strip() is truthy (not empty after stripping), use it. Otherwise, substitute ' '.

def parse_table(content):
    parsed_data = {}
    current_section = None
    headers = []
    temp_data = []
    current_row = None

    for line_num, line in enumerate(content, start=1):
        line = line.strip()
        if line.startswith("NAME: "):
            if current_section:
                print(f"Section parsed: {current_section}")
                parsed_data[current_section] = temp_data
                temp_data = []
            current_section = line.split("NAME: ")[1].strip()
            continue

        if not line or line.startswith('+'):
     #Skipping separator and empty lines.
            current_row = None  # Reset on separator
            continue

        #Identify headers.
        if line.startswith('| Installment'):
            headers = clean_and_split_row(line)
            continue

        # Process table rows
        if '|' in line:
            row = clean_and_split_row(line)

            # Align rows with headers
            while len(row) < len(headers):
                print(f"Row length mismatch. Appending empty values to row: {row}")
                row.append(' ')
            row_dict = dict(zip(headers, row))

            if current_row:
                # Merge multiline entries into the current row
                for key, value in row_dict.items():
                    if value.strip():
                        current_row[key] += f" {value}"  # Concatenate multiline data
            else:
                # Start a new row
                current_row = row_dict
                temp_data.append(current_row)
         #       print(f"New row added: {current_row}")

    # Add the last section
    if current_section:
        print(f"Final section parsed: {current_section}")
        parsed_data[current_section] = temp_data
    print("Table parsing complete.")
    return parsed_data

def format_show_review(input_text):
    categories = [
        "Main", "Story / Plot", "Non-Plot", "Humor", "Fan-service Toleration",
        "Dialogue", "World-building", "Characters", "Visuals", "Sound", "Enjoyment"
    ]

    # Split the input into sections by seasons
    seasons = re.split(r"=== (Season|Movie) (\d+) ===", input_text)
    if seasons[0].strip() == '':
        seasons.remove(seasons[0])
    formatted_output = ""
    # thing = (len(seasons) / 3) - 1
    for i in range(0, len(seasons)-1, 3):  # Seasons are split as [before, season/movie, number, text, season/movie, number, text,...]
        if seasons[i] == 'Season':
            season_number, indy = seasons[i+1], 'Season'
        if seasons[i] == 'Movie':
            season_number, indy = seasons[i+1], 'Movie'
        season_text = seasons[i + 2]
        formatted_output += f"=== {indy} {season_number} ===\n"

        for category in categories:
            # Match category, score, and review text until the next category or end of season text
            pattern = rf"{category}: ([\d.]+ / 10)(.*?)(?=(?:{'|'.join(categories)}):|$)"
            match = re.search(pattern, season_text, re.DOTALL)

            if match:
                rating = match.group(1).strip()
                review = match.group(2).strip()

                formatted_output += f"{category}: {rating}\n"
                if review:
                    formatted_output += f"{review}\n"
                formatted_output += "\n"
            else:
                continue

    return formatted_output.strip()

parsed_data = parse_table(content)

def rename_files_in_folder(folder_path, base_name, season_number):
    try:
        # Get a list of files in the folder
        files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
        # Sort files to ensure consistent numbering
        files.sort()
        for index, filename in enumerate(files, start=1):
            # Get the file extension
            file_extension = os.path.splitext(filename)[1]
            # Create the new name
            new_name = f"{base_name}S{season_number}E{index}{file_extension}"
            # Get the full old and new file paths
            old_file_path = os.path.join(folder_path, filename)
            new_file_path = os.path.join(folder_path, new_name)
            # Rename the file
            os.rename(old_file_path, new_file_path)
        print("Files have been renamed successfully.")
    except Exception as e:
        print(f"An error occurred: {e}")

def slice_rows(sentence, start, end):
    rows = sentence.strip().split('\n')
    sliced_rows = [row[start:end] for row in rows]
    trimmed_rows = [row.rstrip() for row in sliced_rows]
    return '\n'.join(trimmed_rows)

def calc_days(startdate_str, enddate_str):
    date_format = "%d/%m/%Y"

    # convert input strings (13/12/2024) into datetime objects
    startdate = datetime.strptime(startdate_str, date_format)
    enddate = datetime.strptime(enddate_str, date_format)
    delta = enddate - startdate
    days = delta.days + 1
    return days

def get_show_data():
    show_data = []
    scores = pyperclip.paste()
    floatscores = list(map(float, scores.split(', ')))  # Get scores from clipboard
    season_info = input('Input the amount of episodes in each installment (comma-separated): ') # if there are 4 episodes in one season, input "0, 4".
    season_types = input('Input the types of each installment (Season/Season_Part/OVA/Movie, comma-separated): ')
    if season_types == '' or season_types.isdigit():
        multiplier = 1
        if season_types.isdigit():
            multiplier = int(season_types)
        season_types = "Season, "*multiplier
        season_types = season_types[:-2]
    seasons = list(map(int, season_info.split(', ')))
    types = season_types.split(', ')

    total_episodes = 0
    weighted_sum = 0
    seasonavgs = []
    ovrlines = []
    ratings = []
    ovrdays = []
    total_9_plus = 0
    total_10 = 0
    all_favourite_scenes = []
    season_count = 0
    ova_count = 0
    movie_count = 0

    for i in range(1, len(seasons)):
        start = seasons[i - 1]
        end = seasons[i]
        installment_scores = floatscores[start:end]
        installment_avg = round(sum(installment_scores) / len(installment_scores), 2)
        seasonavgs.append(installment_avg)
        num_episodes = end - start
        total_episodes += num_episodes
        weighted_sum += installment_avg * num_episodes
        means = []
        for score in installment_scores:
            mean = score - installment_avg
            mean = mean**2
            means.append(mean)
        allmeans = sum(means)
        variance = allmeans / len(installment_scores)
        deviation = round(variance ** 0.5, 2)

        nine_plus_episodes = [index + 1 for index, score in enumerate(installment_scores) if score >= 9]
        ten_episodes = [index + 1 for index, score in enumerate(installment_scores) if score == 10]
        total_9_plus += len(nine_plus_episodes)
        total_10 += len(ten_episodes)

        current_type = types[i - 1]
        if 'Season' in types[i-1] and 'Part' not in types[i-1]:
            if i > 1 and 'Part' in types[i-2]:
                season_count += 1
            season_count += 1
            installment_name = f"Season {season_count}"
        elif 'Part' in types[i-1]:
            broke = types[i-1].split(' ')
            installment_name = f"Season {broke[1]} Part {broke[3]}"
        elif types[i-1].lower() == 'ova':
            ova_count += 1
            installment_name = f"OVA {ova_count}"
        elif types[i-1] == 'Movie':
            movie_count += 1
            installment_name = f"Movie {movie_count}"

        show_data.append({
            "Installment": installment_name,
            "Score": f"{installment_avg}/10",
            "Episodes": num_episodes,
            "Ratings": f"{installment_avg}, {installment_scores}\n+-{deviation}p\n",
            "Arcs": "",
            "9+ Episodes": nine_plus_episodes,
            "10/10 Episodes": ten_episodes,
            "Favourite Scenes": [],
            "Music": "",
            "Review": "",
            "History": ""
        })
    aa, newdate = [], []
    # Calculate the overall average rating
    if total_episodes > 0:
        weighted_avg = round(weighted_sum / total_episodes, 2)
    else:
        weighted_avg = 0

    if len(seasons) != 2:
        ovrre = int(input('Number of series rewatches: '))
        # Allow user to modify the overall average rating
        print(f'The average(s) is (are) {seasonavgs}. The weighted overall average is {weighted_avg}.')
        wha = 'N'
        while wha == 'N':
            rating_input = input('What would you like the overall rating(s) to be? (comma-separated for each installment): ')
            ratings = list(map(float, rating_input.split(', ')))
            for i in range(len(ratings)):
                close_shows = find_shows_by_score(parsed_data, ratings[i], 1.0)
                insertedscore = ratings[i]
                score = float(insertedscore)
                close_shows.append((f"XXXXXXXXX", None, score))
                close_shows.sort(key=lambda x: x[2], reverse=True)
                clear_screen()
                display_reviews(close_shows, f"Close to {insertedscore} (loop {i+1}):")
            wha = input('\nAre you sure about those ratings? y/s/Anything\n')
            if wha == 's':
                while True:
                    query = input('Entered Search Mode. Input \"EXIT\" to exit, or a query like this: In/Spectre; Average; Review\n')
                    if query.lower() in ('exit', 'e', 'stop'):
                        break
                    print(search(query))
                wha = input('\nAre you sure about those ratings? y/n.\n')
            if wha == 'y':
                for i in range(len(ratings)):
                    aaa = input(f'Input details for rewatches of {show_data[i]["Installment"]} like this: 9.0, 13/12/2024.\n')
                    if aaa == '':
                        startdate = input(f'Input the start date of watching {show_data[i]["Installment"]}: ')
                        if startdate == '':
                            show_data[i]["History"] = f"No data available."
                            ovrdays = 'Unknown.'
                        else:
                            enddate = input(f'Input the end date of watching {show_data[i]["Installment"]} ')
                            days = calc_days(startdate, enddate)
                            bfactor = int(show_data[i]["Episodes"]) / days
                            ovrdays.append(days)
                            show_data[i]["History"] = (
                                f"Rewatchability: Unknown.\n"
                                f"{bingeability(bfactor)} ({round(float(bfactor), 2)} episodes per day within time frame: {startdate} - {enddate})")
                    else:
                        aa.append(aaa)
                        data = (', ').join(aa).split(', ')
                        watches = []
                        watches = [(float(data[i]), data[i + 1]) for i in range(0, len(data), 2)]
                        newestwatch = ratings[i]
                        startdate = input(f'Input the start date of watching {show_data[i]["Installment"]}: ')
                        enddate = input(f'Input the end date of watching {show_data[i]["Installment"]} ')
                        newdate.append(enddate)
                        rfactor, rewatchability = calculate_rewatchability_with_dates(newestwatch, newdate, watches)
                        days = calc_days(startdate, enddate)
                        bfactor = int(show_data[i]["Episodes"]) / days
                        ovrdays.append(days)

                        show_data[i]["History"] = (
                            f"{rewatchability} [{round(float(rfactor), 2)}]\nWatches: {watches}]\n"
                            f"{bingeability(bfactor)} ({round(float(bfactor), 2)} episodes per day within time frame: {startdate} - {enddate})")
                if ovrdays != 'Unknown.': ovrdays = sum(ovrdays)
                if total_episodes > 0:
                    weighted_avg = round(weighted_sum / total_episodes, 2)
                else:
                    weighted_avg = 0
                break
            else:
                wha = 'N'
        user_weighted_sum = 0
        for i in range(len(seasons) - 1):
            num_episodes = seasons[i + 1] - seasons[i]
            user_weighted_sum += ratings[i] * num_episodes
            show_data[i]["Score"] = f"{ratings[i]}/10"  # Update the scores with user input
        user_weighted_avg = round(user_weighted_sum / total_episodes, 2)
        wha = 'N'
        global truescore
        while wha == 'N':
            truescore = input('The average is ' + str(user_weighted_avg) + '. What would you like the overall score to be? ')
            close_shows = find_shows_by_score(parsed_data, truescore, 1.0)
            score = float(truescore)
            close_shows.append((f"XXXXXXXXX", None, score))
            close_shows.sort(key=lambda x: x[2], reverse=True)
            clear_screen()
            display_reviews(close_shows, f"Close to Average Score, {score}:")
            wha = input('\nAre you sure about those ratings? y/s/Anything\n')
            if wha == 's':
                while True:
                    query = input(
                        'Entered Search Mode. Input \"EXIT\" to exit, or a query like this: In/Spectre; Season 1; Review\n')
                    if query.lower() in ('exit', 'e', 'stop'):
                        break
                    print(search(query))
                wha = input('\nAre you sure about those ratings? y/n.\n')
            if wha == 'y':
                break
            else:
                wha = 'N'
    if len(seasons) == 2:
        ovrre = input("Input the amount of rewatches: ")
        if ovrre == '':
            ovrre = 0
        else:
            ovrre = int(ovrre)
        wha = 'N'
        while wha == 'N':
            rating_input = input(f'The average is {seasonavgs}. What would you like the overall rating to be? ')
            ratings = list(map(float, rating_input.split(', ')))
            score = float(rating_input)
            close_shows = find_shows_by_score(parsed_data, score, 1.0)
            close_shows.append((f"XXXXXXXXX", None, score))
            close_shows.sort(key=lambda x: x[2], reverse=True)
            clear_screen()
            display_reviews(close_shows, f"Close to Average Score, {score}")
            wha = input('\nAre you sure about those ratings? y/s/Anything\n')
            if wha == 's':
                while True:
                    query = input(
                        'Entered Search Mode. Input \"EXIT\" to exit, or a query like this: In/Spectre; Season 1; Review\n')
                    if query.lower() in ('exit', 'e', 'stop'):
                        break
                    print(search(query))
                wha = input('\nAre you sure about those ratings? y/n.\n')
            if wha == 'y':
                aaa = input(f'Input details for rewatches like this: 9.0, 13/12/2024.\n')
                if aaa == '':
                    startdate = input(f'Input the start date of watching {show_data[0]["Installment"]}: ')
                    if startdate == '':
                        show_data[0]["History"] = f"No data available."
                        ovrdays = 'Unknown.'
                    else:
                        enddate = input(f'Input the end date of watching {show_data[0]["Installment"]} ')
                        days = calc_days(startdate, enddate)
                        bfactor = int(show_data[0]["Episodes"]) / days
                        ovrdays.append(days)
                        show_data[0]["History"] = (
                            f"Rewatchability: Unknown.\n"
                            f"{bingeability(bfactor)} ({round(float(bfactor), 2)} episodes per day within time frame: {startdate} - {enddate})")
                else:
                    aa.append(aaa)
                    data = (', ').join(aa).split(', ')
                    watches = []
                    watches = [(float(data[i]), data[i + 1]) for i in range(0, len(data), 2)]
                    newestwatch = ratings[0]
                    startdate = input(f'Input the start date: ')
                    enddate = input('Input the end date: ')
                    newdate.append(enddate)
                    rfactor, rewatchability = calculate_rewatchability_with_dates(newestwatch, newdate, watches)
                    days = calc_days(startdate, enddate)
                    bfactor = int(show_data[0]["Episodes"]) / days
                    bingeability(bfactor)
                    ovrdays.append(days)

                    show_data[0]["History"] = (
                        f"{rewatchability} [{round(float(rfactor), 2)}]\nWatches: {watches}]\n"
                        f"{bingeability(bfactor)} ({round(float(bfactor), 2)} episodes per day within time frame: {startdate} - {enddate})")
                    break
                if ovrdays != 'Unknown.': ovrdays = sum(ovrdays)
            else:
                wha = 'N'
        show_data[0]["Score"] = f"{ratings[0]}/10"  # Update the scores with user input
        user_weighted_avg = ratings[0]
        truescore = user_weighted_avg

    # Calculate percentage of 9+ and 10 episodes
    percent_9_plus = round((total_9_plus / total_episodes) * 100) if total_episodes > 0 else 0
    percent_10 = round((total_10 / total_episodes) * 100) if total_episodes > 0 else 0

    # Allow user to add favorite scenes for all installments
    scenes_input = input('Paste your favourite scenes (format: s1e1 - 13:47 {X}, s1e6 - 54:22 {X}, s1e12 - 33:21 {A+}, s2e1 - 00:01 {S}, s2e3 - 19:44 {B}, s2e10 - 12:00 {X}):\n')
    if scenes_input == '':
        global name
        name = input('Anime name: ')
        all_favourite_scenes = 'N/A'
        for data in show_data:
            data["Favourite Scenes"] = "N/A"
    else:
        scenes = [scene.strip() for scene in scenes_input.split(',')]
        name = input('Anime name: ')

        roman_numerals = [
            "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
            "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX"
        ]

    # Print formatted scenes separately
        print("Formatted scenes:")
        formatted_scenes = []
        for scene in scenes:
            season_episode, time_and_note = scene.split(' - ')
            if 'p' in season_episode:
                type_indicator = 'Season Part'
                season_episode_num = season_episode[1:]
            elif season_episode.startswith('ova'):
                type_indicator = 'OVA'
                ovr_indicator = 'ova'
                season_episode_num = season_episode[3:]
            elif season_episode.startswith('mov'):
                type_indicator = 'Movie'
                ovr_indicator = 'mov'
                season_episode_num = season_episode[3:]
            else:
                type_indicator = 's'
                season_episode_num = season_episode[1:]

            if season_episode_num:
                season = int(season_episode_num[0])
                if type_indicator == 'Season Part':
                    partnum = season_episode_num[2]
                    episode = season_episode_num[4:]
                else:
                    episode = season_episode_num[2:]
                time, note = time_and_note.split(' {')
                note = note.strip('}')
                if note != "X":
                    if type_indicator == 'Season Part':
                        formatted_scene = f"{name} {roman_numerals[season-1]} P{int(partnum)} - Episode {episode} - {time} {{{note}}}"
                        print(formatted_scene)
                        formatted_scenes.append(formatted_scene)
                        clean_scene = f"s{season}p{partnum}e{episode} - {time} {{{note}}}"
                        all_favourite_scenes.append(clean_scene)
                        continue
                    elif type_indicator == 'Movie' or type_indicator == 'OVA':
                        formatted_scene = f"{name} {type_indicator} {roman_numerals[season - 1]} - Episode {episode} - {time} {{{note}}}"
                        print(formatted_scene)
                        formatted_scenes.append(formatted_scene)
                        clean_scene = f"{ovr_indicator}{season}e{episode} - {time} {{{note}}}"
                        all_favourite_scenes.append(clean_scene)
                        continue
                    else:
                        formatted_scene = f"{name} {roman_numerals[season-1]} - Episode {episode} - {time} {{{note}}}"
                        print(formatted_scene)
                        formatted_scenes.append(formatted_scene)
                        clean_scene = f"{type_indicator}{season}e{episode} - {time} {{{note}}}"
                        all_favourite_scenes.append(clean_scene)

    # Add scenes to the table without numbers inside brackets, the brackets, and spaces
        for scene in scenes:
            season_episode, time_and_note = scene.split(' - ')
            if 'p' in season_episode:
                season_episode_num = season_episode[1:]
                type_indicator = None
            elif season_episode.startswith('ova'):
                type_indicator = 'OVA'
                season_episode_num = season_episode[3:]
            elif season_episode.startswith('mov'):
                type_indicator = 'Movie'
                season_episode_num = season_episode[3:]
            else:
                type_indicator = 'Season'
                season_episode_num = season_episode[1:]

            if season_episode_num:
                if 'p' in season_episode:
                    season = int(season_episode_num[0])
                    partnum = int(season_episode_num[2])
                    episode = season_episode_num[4:]
                else:
                    season = int(season_episode_num[0])
                    episode = season_episode_num[2:]
                time, note = time_and_note.split(' {')
                note = note.strip('}')
                clean_scene = f"e{episode} - {time}"
                # Adjust index for show_data
                for data in show_data:
                    if 'p' in season_episode:
                        if data["Installment"].startswith('Season') and data["Installment"].endswith('Part ' + str(partnum)):
                            data["Favourite Scenes"].append(clean_scene)
                    elif data["Installment"].startswith(type_indicator) and data["Installment"].endswith(f'{type_indicator} ' + str(season)):
                        data["Favourite Scenes"].append(clean_scene)

    # Join scenes for each installment into a single string
        for data in show_data:
           data["Favourite Scenes"] = ', '.join(data["Favourite Scenes"])
    if all_favourite_scenes == 'N/A':
        all_favourite_scenes = 'N/A'
    else:
        all_favourite_scenes = ', '.join(all_favourite_scenes)
    indicator = ''
    for data in show_data:
        answer = input(f'Is the music of {data["Installment"]} worth checking out? (y/n/f)\n')
        if answer == "f":
            print("Entered formatting mode. Don't forget to fill out AND SAVE!!! the listexample.txt document, format: *Platform* --- *Ratings*.")
            ind = input('Which platform - y/s/f: ')
            musicformatter('C:\\Users\\Administrator\\Desktop\\listexample.txt', ind)
            answer = 'y'
        if answer.startswith('y'):
            indicator = True
            print('Paste all of the music installments, separated by a newline (format: Opening 1 : Monoke - 9.0/10). Input "stop" once you\'re done.')
            contents = []
            linenum = 0  # basically the amount of installments
            while True:
                line = input()
                linenum += 1
                if line == "stop":
                    break
                contents.append(line)
            data["Music"] = '\n'.join(contents)
            linenum = linenum - 1
            ovrlines.append(linenum)
        elif answer.startswith('n'):
            linenum = 0
            ovrlines.append(linenum)
            data["Music"] = 'Unworthy.'
    ovrlines = sum(ovrlines)

    # Append the final overall average to the data
    if indicator == True:
        total_music = int(input('How many OPs, OSTs, and EDs was there altogether? '))
        shitsucks = ovrlines*100 / total_music
        composers = input('Who composed the music? (Format: Uedo Shin (OP1), Genichiro Ashina (OST1), Urara Ui (ED1), where 1 is the season number): ')
        music_percent = f"{ovrlines}/{total_music} worthy, or {round(shitsucks, 2)}%."
    elif indicator == '':
        music_percent = 'Unworthy.'
        composers = 'Irrelevant.'
    show_data.append({
        "Installment": "Average",
        "Score": f"{user_weighted_avg}/10",
        "Episodes": total_episodes,
        "Ratings": f"{weighted_avg}/10",
        "Arcs": "",
        "9+ Episodes": f'{total_9_plus}/{total_episodes} ({percent_9_plus}%)',
        "10/10 Episodes": f'{total_10}/{total_episodes} ({percent_10}%)',
        "Music": f'{music_percent}\nComposers: {composers}',
        "Favourite Scenes": f'{all_favourite_scenes}',
        "Review": "",
        "History": ""
    })
    matches = []
    # Allow user to write a review for each installment
    for data in show_data:
        if data["Installment"] == 'Average':
            if ovrdays == 'Unknown.':
                data["History"] = f"No information available."
            else:
                data["History"] = f"Days spent: {ovrdays}\n{bingeability(total_episodes / ovrdays)} ({round((total_episodes / ovrdays), 2)} episodes per day)\nNumber of rewatches: {ovrre}"
            categories = [
                "Main", "Story / Plot", "Non-Plot", "Humor", "Fan-service Toleration",
                "Dialogue", "World-building", "Characters", "Visuals", "Sound", "Enjoyment"
            ]
            print(f'Input or paste your Overall Review for {data["Installment"]}. Type "stop" on a separate line to stop. Format:\n=== X ===\nMain: \nStory / Plot: \nNon-Plot: \nHumor: \nFan-service Toleration: \nDialogue: \nWorld-building: \nCharacters: \nVisuals: \nSound: \nEnjoyment: ')
            # Compute overall totals per category.
            overall = {cat: [0, 0] for cat in categoriz}
            for ep_data in episodes.values():
                for cat, counts in ep_data.items():
                    overall[cat][0] += counts[0]
                    overall[cat][1] += counts[1]

            header = ["Episode"] + categoriz

            # Loop through each season using the boundaries in `seasons`
            for season_index in range(len(seasons) - 1):
                season_start = seasons[season_index] + 1  # first episode of this season
                season_end = seasons[season_index + 1]  # last episode of this season

                # Filter the episodes that belong in the current season
                season_episodes = [ep for ep in sorted(episodes.keys())
                                   if season_start <= ep <= season_end]

                # If no episodes in this range, skip to the next season
                if not season_episodes:
                    continue

                season_table = []
                # Prepare a per-season overall dictionary
                season_overall = {cat: [0, 0] for cat in categoriz}

                # Build the table rows for each episode in this season
                for ep in season_episodes:
                    row = [f"asps{ep}"]
                    for cat in categoriz:
                        plus, minus = episodes[ep][cat]
                        row.append(format_count(plus, minus))
                        # Sum counts for the overall row of this season
                        season_overall[cat][0] += plus
                        season_overall[cat][1] += minus
                    season_table.append(row)

                # Append an overall row at the end of the season's table
                overall_row = ["OVR"]
                for cat in categoriz:
                    plus, minus = season_overall[cat]
                    overall_row.append(format_count(plus, minus))
                season_table.append(overall_row)

                # Print the table for this season, optionally labelling it
                print(f"Season {season_index + 1} (episodes {season_start} to {season_end}):")
                print(tabulate(season_table, headers=header, tablefmt="presto"))
                print("\n")  # blank line between tables

            wha = 'N'
            currloop = None
            while wha != 'y':
                contents = []
                while True:
                    line = input()
                    if line == "stop":
                        break
                    contents.append(line)
                revyew = '\n'.join(contents)
                newcat = extract_ratings_by_season(revyew)
                for section, rows in parsed_data.items():
                    currentname = None
                    for row in rows:
                        if row["Installment"] == 'Average':
                            if revyew.startswith('='):
                                oldcat = format_show_review(row["Review"])
                                oldcat = extract_ratings_by_season(oldcat)
                                m = 1
                                for newcat_season in newcat:
                                    if newcat_season.startswith('m'):
                                        newcatindygo = 'm'
                                    elif newcat_season.startswith('s'):
                                        newcatindygo = 's'
                                    else:
                                        newcatindygo = ''
                                    for seasonnum in oldcat:
                                        if seasonnum.startswith('m'):
                                            oldcatindygo = 'm'
                                        elif seasonnum.startswith('s'):
                                            oldcatindygo = 's'
                                        else:
                                            oldcatindygo = ''
                                            continue
                                        currentnum = None
                                        m = int(newcat_season[1:])
                                        for i in range(len(oldcat[seasonnum])):
                                            if newcat[f"{newcatindygo}{m}"][i] == None or oldcat[seasonnum][i] == None:
                                                continue
                                            check = newcat[f"{newcatindygo}{m}"][i] - oldcat[seasonnum][i]
                                            if abs(check) <= 1:
                                                if currloop != m:
                                                    if currloop != len(newcat) and m != 1:
                                                        matches.append(f'={m}___________{m}=')
                                                    currloop = m
                                                if currloop == m:
                                                    if oldcat[seasonnum][i] > newcat[f"{newcatindygo}{m}"][i]:
                                                        indi = '+'
                                                        color_code = "\033[92m" #green
                                                    if oldcat[seasonnum][i] < newcat[f"{newcatindygo}{m}"][i]:
                                                        indi = '-'
                                                        color_code = "\033[91m" #red
                                                    if oldcat[seasonnum][i] == newcat[f"{newcatindygo}{m}"][i]:
                                                        indi = ''
                                                        color_code = "\033[90m" #idk
                                                    color = "\033[0m" #reset
                                                    if oldcatindygo == 'm':
                                                        endear = 'Movie'
                                                    else:
                                                        endear = 'Season'
                                                    if section != currentname:
                                                        matches.append(f"\n||| {section}; Average; Review |||")
                                                        matches.append(f"={m}___________{m}=")
                                                        matches.append(f"- {endear} {seasonnum.strip('sm')}")
                                                        matches.append(f"-- {categories[i]}: {oldcat[seasonnum][i]} {color_code}{indi}{round(abs(check), 2)}{color}.")
                                                    if section == currentname:
                                                        if seasonnum != currentnum:
                                                            matches.append(f"- {endear} {seasonnum.strip('sm')}")
                                                            matches.append(f"-- {categories[i]}: {oldcat[seasonnum][i]} {color_code}{indi}{round(abs(check), 2)}{color}.")
                                                        elif seasonnum == currentnum:
                                                            matches.append(f"-- {categories[i]}: {oldcat[seasonnum][i]} {color_code}{indi}{round(abs(check), 2)}{color}.")
                                                    currentnum = seasonnum
                                                    currentname = section
                                                    currloop = m
                                            else:
                                                continue
                            else: continue
                        else:
                            continue

                if matches != []:
                    for line in matches:
                        if line.startswith("\n|||") or line.startswith("|||"):
                            curr_title = line.split("|||")[1].split(";")[0].strip()
                            styled_matches.append(line)
                        elif line.startswith('='):
                            styled_matches.append(line)
                        elif line.startswith("- Season") or line.startswith("- Movie"):
                            current_season = line.strip()
                            styled_matches.append(line)
                        elif line.startswith("--"):
                            # Try to extract the category
                            try:
                                category = line.split(":")[0][3:].strip()  # Skip the "-- "
                                rest = line.split(":")[1]
                            except IndexError:
                                styled_matches.append(line)
                                continue

                            # Check if there's a matching exception style
                            color = pillars.get(curr_title, {}).get(current_season, {}).get(category, None)
                            reset = "\033[0m"
                            if color:
                                styled_line = f"{color}-- {category}{reset}: {rest.strip()}"
                                styled_matches.append(styled_line)
                            else:
                                styled_matches.append(line)
                        else:
                            styled_matches.append(line)

                    for match in styled_matches:
                        print(f"{match}")
                    words = 'shallow+...', 'shallow+... (comedy)', 'meaningful+...', 'meaningful+... (comedy)', 'slow+...'
                    color = "\033[0m"
                    print("\n__________\nREMINDER:|\n" + "\u203E"*10)
                    for word in words:
                        print(f"{subset_codes[words.index(word)]}{word}{color}")
                    wha = input('Happy? (y/n/s): ')
                    if wha == 'y':
                        data["Review"] = revyew
                        break
                    elif wha == 's':
                        while True:
                            query = input('Entered Search Mode. Input \"EXIT\" to exit, or a query like this: In/Spectre; Average; Review\n')
                            if query.lower() in ('exit', 'e', 'stop'):
                                break
                            OPAN = search(query)
                            print(highlight_opan_for_title(OPAN, matches, query))
                elif matches == []:
                    if newcat == []:
                        data["Review"] = 'No review available.'
                    else:
                        data["Review"] = revyew
                        break
        else:
            print(f'Input or paste your review for {data["Installment"]}. Type "stop" on a separate line to stop.')
            contents = []
            while True:
                line = input()
                if line == "stop":
                    break
                elif line.startswith("asps"):
                    parts = line.split(":", 1)
                    if len(parts) != 2:
                        continue
                    episode_id = parts[0].strip()  # e.g., "asps1"
                    # Extract digits to get the episode number.
                    ep_num_str = ''.join(filter(str.isdigit, episode_id))
                    if not ep_num_str:
                        continue
                    episode_number = int(ep_num_str)

                    # Initialize the episode entry if not already created.
                    if episode_number not in episodes:
                        episodes[episode_number] = {cat: [0, 0] for cat in categoriz}

                    ratings_part = parts[1].strip()
                    # Split by comma; tokens look like "main++-" or "np--+"
                    tokens = ratings_part.split(",")
                    for token in tokens:
                        token = token.strip()
                        if not token:
                            continue
                        # Use regex to capture category name and rating string.
                        match = re.match(r"([a-zA-Z]+)([+\-]+)", token)
                        if not match:
                            continue
                        cat = match.group(1)
                        rating_str = match.group(2)
                        plus_count = rating_str.count('+')
                        minus_count = rating_str.count('-')
                        # Only update if the category is recognized.
                        if cat in categoriz:
                            episodes[episode_number][cat][0] += plus_count
                            episodes[episode_number][cat][1] += minus_count
                elif line.startswith("mvp"):
                    match = re.match(r"mvp(\d+): (.+)", line)
                    if match:
                        episode = int(match.group(1))
                        mvp_names = match.group(2)
                        names = [name.strip() for name in mvp_names.split('.') if name.strip()]
                        #names = re.findall(r"\b\w+\b", match.group(2))  # Extract words only
                        for dame in names:
                            mvp_counts[dame] += 1
                            mvp_by_episode[episode].append(dame)
                else: contents.append(line)
            if contents == []:
                data["Review"] = 'No data available.'
            else: data["Review"] = '\n'.join(contents)

    arc_avgs = []
    arcmvps = []
    while True:
        answer = input('Arcs: n/anything\n')
        if answer == 'n':
            for i in range(len(seasons)):
                show_data[i]["Arcs"] = "No information available."
            break

        for i in range(len(seasons)):
            arc_avgs = []
            if show_data[i]["Installment"] == "Average":
                kawai = []
                mvp = input("MVP of the show: ")
                for dame in arcnames:
                    print(dame)
                ranks = input("Now, rank them (you're welcome to just use numbers separated by a comma): ")  # 3, 1, 2
                if len(ranks) > 1:
                    ranks = ranks.split(', ')
                ranking = list(map(int, ranks))
                for f in range(len(ranks)):
                    kawai.append(f"{f+1}. {arcnames[ranking[f] - 1]}")
                show_data[i]["Arcs"] = "** Arcs ** \n" + "\n".join(kawai) + f"\n\n** MVPs: **\n- Official MVP: {mvp}\n- Official MVPs by count: {format_words(arcmvps)}.\n- MVPs by count:\n" + "\n".join(f" : {i+1} : {dame}: {count}." for i, (dame, count) in enumerate(sorted(mvp_counts.items(), key=lambda x: -x[1])))
            else:
                arc_info = input(f'Input the amount of episodes in each arc of {show_data[i]["Installment"]} (comma-separated): ') # "0, 4" for one arc of 4 episodes.
                arcs = list(map(int, arc_info.split(', ')))
                if len(arcs) != 2:
                    for k in range(1, len(arcs)):
                        arc_scores = floatscores[arcs[k - 1]:arcs[k]]
                        arc_avg = round(sum(arc_scores) / len(arc_scores), 2)
                        arc_avgs.append(arc_avg)
                    arc_input = input(f'The averages are {arc_avgs}. Input official ratings, comma-separated for each arc: ')
                    arcratings = list(map(float, arc_input.split(', ')))

                    allarcs = []
                    print(f"Currently on {show_data[i]['Installment']}.")
                    for o in range(len(arcs) - 1):
                        arcname = input('Arc name: ')
                        print(f'Input or paste your review for {arcname}. Type "stop" on a separate line to stop.')
                        contents = []
                        while True:
                            line = input()
                            if line == "stop":
                                break
                            contents.append(line)
                        content = '\n'.join(contents)
                        start, end = (arcs[o] + 1), arcs[o+1]
                        arcnames.append(f"{arcname} [{start} - {end}]")
                        mvp = input("MVP of the arc: ")
                        arcmvps.append(mvp)
                        allarcs.append(f"=== {arcname} ({start} - {end}): {arcratings[o]}/10 (AVG: {arc_avgs[o]}) ===\nOfficial MVP of the arc: {mvp}.\n{mvp_in_range(start, end)}\n{content}\n")
                    if show_data[i]["Installment"] != "Average":
                        show_data[i]["Arcs"] = '\n'.join(allarcs)

                elif len(arcs) == 2:
                    arc_scores = floatscores[arcs[0]:arcs[1]]
                    arc_avg = round(sum(arc_scores) / len(arc_scores), 2)
                    arc_input = input(f'The average is {arc_avg}. Input official rating: ')
                    arcratings = float(arc_input)

                    allarcs = []
                    print(f"Currently on {show_data[i]['Installment']}.")
                    arcname = input('Arc name: ')
                    print(f'Input or paste your review for {arcname}. Type "stop" on a separate line to stop.')
                    contents = []
                    while True:
                        line = input()
                        if line == "stop":
                            break
                        contents.append(line)
                    content = '\n'.join(contents)
                    start, end = (arcs[0] + 1), arcs[1]
                    arcnames.append(f"{arcname} [{start} - {end}]")
                    mvp = input("MVP of the arc: ")
                    arcmvps.append(mvp)
                    allarcs.append(f"=== {arcname} ({start} - {end}): {arcratings}/10 (AVG: {arc_avg}) ===\nOfficial MVP of the arc: {mvp}.\n{mvp_in_range(start, end)}\n{content}\n")
                    if show_data[i]["Installment"] != "Average":
                        show_data[i]["Arcs"] = '\n'.join(allarcs)
        break
    return show_data

def wrap_text(text, width):
    return '\n'.join(textwrap.wrap(text, width))
def text_wrapper(text, wide):
    wrapper = textwrap.TextWrapper(width = wide, replace_whitespace=False)
    return wrapper.fill(text)

def create_table(show_data):
    table_data = [
        [d["Installment"],
         d["Score"],
         d["Episodes"],
         text_wrapper(str(d["Ratings"]), 71),
         d["Arcs"],
         d["9+ Episodes"], d["10/10 Episodes"],
         d["Music"],
         text_wrapper(str(d["Favourite Scenes"]), 57),
         d["Review"],
         d["History"]]
        for d in show_data
    ]
    headers = ["Installment", "Score", "Episodes", "Ratings", "Arcs", "9+ Episodes", "10/10 Episodes", "Music", "Favourite Scenes", "Review", "History"]
    table = tabulate(table_data, headers=headers, tablefmt="grid")
    return table

def main():
    show_data = get_show_data()
    table = create_table(show_data)

    with open("output.txt", "w", encoding='utf-8') as f:
        f.write(table)
    print('NAME: ' + name)
    print('RATING: ' + str(truescore) + '/10')
    print(table)

answer = input('What would you like to do? Current options are: Table (t), Format Scenes (fs), Unwinder (uw), Search (s), File Renamer (rf), Review Formatting (f).\n')
if answer == 't':
    if __name__ == "__main__":
        main()

elif answer == 'uw':
    file_path = "C:\\Users\\Administrator\\Desktop\\listexample.txt"
    with open(file_path, 'r', encoding='utf-8') as file:
        goal = file.readlines()
    thee = parse_table(goal)
    unwinder(0, "Goblin Slayer", thee, installment_name=None)

elif answer == 's':
    while True:
        query = input(
            'Entered Search Mode. Input \"EXIT\" to exit, or a query like this: In/Spectre; Season 1; Favourite Scenes\n')
        if query.lower() in ('exit', 'e', 'stop'):
            break
        print(search(query))

elif answer == 'f':
    numbersss = input('Which episode do we start at (default is 0) and how many episodes is there: ')  # 12
    if numbersss != '':
        if len(numbersss) > 1:
            startpoint, epnum = numbersss.split(', ')
        else:
            startpoint = 0
            epnum = numbersss
        k = 0
        epnum = int(epnum) + int(startpoint)
        for i in range(int(startpoint), int(epnum)):
            print(f"{{{k + 1}}} \nmvp{i + 1}: \nasps{i + 1}: ")
            k += 1
    print('\n\n|| Average Review Format ||Format:\n=== X ===\nMain: \nStory / Plot: \nNon-Plot: \nHumor: \nFan-service Toleration: \nDialogue: \nWorld-building: \nCharacters: \nVisuals: \nSound: \nEnjoyment: ')
    songnum = int(input("number of songs: "))
    for i in range(songnum):
        print(f"{i+1} - ")

elif answer == 'rf':
    answer = input('a. Regular file renamer.\nb. Music file renamer.\n')
    if answer in ('a', ''):
        def renamewithbrackets(folder_path, show_name, season_number):
            try:
                files = sorted(os.listdir(folder_path))
                sub_count = 1
                vid_count = 1
                all_items = os.listdir(folder_path)
                print(f"Found {len(all_items)} items.")
                language = input('Input the language of the subtitles, if it exists (no square brackets): ')
                for filename in all_items:
                    if filename.lower().endswith('.mkv'):
                        thing = '.mkv'
                        ind = 1
                    elif filename.lower().endswith('.mp4'):
                        thing = '.mp4'
                        ind = 1
                    elif filename.lower().endswith('.srt'):
                        thing = '.srt'
                        ind = 1
                    if ind == 1:
                        try:
                            if thing == '.srt':
                                old_path = os.path.join(folder_path, filename)
                                new_filename = f"[{language}] {show_name} [{season_number}x{str(sub_count).zfill(2)}]{thing}"
                                new_path = os.path.join(folder_path, new_filename)
                                sub_count += 1

                            elif thing in ('.mp4', '.mkv'):
                                old_path = os.path.join(folder_path, filename)
                                new_filename = f"{show_name} [{season_number}x{str(vid_count).zfill(2)}]{thing}"
                                new_path = os.path.join(folder_path, new_filename)
                                vid_count += 1

                            else:
                                continue

                            print(f"Renaming:\n  From: {old_path}\n  To:   {new_path}")

                            if os.path.exists(new_path):
                                print(f"Skipping {filename} — target name already exists: {new_filename}")
                                continue

                            os.rename(old_path, new_path)
                            print(f"Renamed: {filename} → {new_filename}")

                        except Exception as e:
                            print(f"Error renaming {filename}: {e}")
                    else:
                        continue
            except Exception as e:
                print(f"Error: {e}")


        if __name__ == "__main__":
            id = 'continue'
            prevshow = ''
            prevseason = ''
            prevpath = ''
            while id != 'stop':
                if prevshow == '':
                    show = input("Enter the show name (e.g., Naruto): ").strip()
                else:
                    show = prevshow

                if id == 'ssreg':
                    season = 1 + prevseason
                elif prevseason == '':
                    season = int(input("Enter the season number (e.g., 1): ").strip())

                if prevpath == '':
                    roughpath = input('-> Path to your media folder: ')
                    roughpaths = roughpath.split('\\')
                    folder = Path("\\\\".join(roughpaths).strip())
                elif id == 'ssreg' and prevpath != '':
                    roughpath = input(f"your previous path was: \n{prevpath}\n. Input current path to your media folder: ")
                    roughpaths = roughpath.split('\\')
                    folder = Path("\\\\".join(roughpaths).strip())

                renamewithbrackets(folder, show, season)

                raw = input('continue, ssreg, ssirreg, or stop? ').strip().lower()
                if raw in ('continue', 'c', ''):
                    id = 'continue'
                    prevshow = ''
                    prevseason = ''
                    prevpath = ''
                elif raw == 'ssreg':
                    id = 'ssreg'
                    prevshow = show
                    prevseason = season
                    prevpath = folder
                elif raw == 'ssirreg':
                    id = 'ssirreg'
                    prevshow = show
                    prevseason = ''
                    prevpath = folder
                elif raw in ('stop', 's'):
                    id = 'stop'

        elif answer in ('b', 'music', 'big sweaty balls'):
            musicfilerenamer()