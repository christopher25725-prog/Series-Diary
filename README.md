# Series Diary

My own Letterboxd-style diary for TV shows: episode-by-episode ratings, season reviews,
episode reviews, character ratings, rankings and yearly awards.

**Live:** https://christopher25725-prog.github.io/Series-Diary/

It's a single self-contained `index.html` (all data and pictures are inside it).

## Install as an app

Open the live link and use the browser's install option: the install icon in the address bar or
menu → *Install Series Diary* (Chrome / Edge), *Add to Home screen* (Android), or Safari → Share →
**Add to Home Screen** (iPhone/iPad).
Installed, it opens in its own window and works offline (`manifest.webmanifest`, `sw.js`, `icons/`).

## What's in it

- **Shows** – poster grid with status (Watching, On Hold, Offscreen, Finished, Dropped, Watchlist), genre filters and sorting, plus All / TV / Anime
- **Anime** – my MyAnimeList list (everything I watched) built in: seasons folded into one show, movies, OVAs and specials as extras, English titles with the Japanese ones underneath, my MyAnimeList scores and how many episodes I watched of each season
- **Show pages** – your rating vs. the episode average, a season-by-season chart, season reviews,
  every episode's rating as a colour strip, episode reviews, characters and story-arc breakdowns
- **Episode reviews** – tap any episode anywhere to read it (picture, rating, date, the whole review, earlier watches), go to the one before or after, or to its season; *Edit* is its own button
- **Characters** – per-season ratings, journal write-ups and portraits; a ranking across all shows
- **Diary** – shows by start/finish date, and every reviewed episode by the day it was written
- **Cast built in** – every anime and the TV shows I never rated characters for come with their main characters and pictures, ready to rate; shows added through TMDB bring their cast along
- **Pictures of the characters, not the actors** – portraits are looked up on TVmaze (TV shows and cartoons) and AniList (anime) by themselves, no key needed; pictures I picked myself are never replaced
- **Search and tap lists** – in rankings and awards, find any show, season, episode or character from the diary and tap it: name, number and my rating come along, and it lands next to the others with that rating; drag to reorder. Episodes and characters also have an *add to list* button of their own
- **Your life in TV** – the stats page: time spent watching, most watched shows, binge day and streaks, best and worst shows, seasons, episodes and characters, genres, networks, the actors I see most, what's waiting on my watchlist and my longest reviews; for everything, only TV or only anime. Tap an actor, a network, a country or a genre to see the shows behind it
- **A background made of my shows** – a dimmed wall of posters on the overview pages (favourites, portraits, that year's shows…), and every show and character page takes on the colours of its own picture
- **Season wrap-up** – log the last episode of a season and one window takes me through the rest: season rating and review, the characters, and my best episodes straight into my lists
- **Rewatches** – a show I've finished offers a rewatch instead of an episode that doesn't exist, and remembers where I was
- **Character reviews per season** – tap a character to read their rating and review season by season; with *★ Rate* or *Edit*, tap a number and write the review right underneath, it saves while typing
- **One character, several shows** – Angel in Buffy and Angel, Saul in Breaking Bad and Better Call Saul: each show keeps its own ratings, but they share one page and count once in the rankings, with the score across all their shows. Related shows I add later get a suggestion to confirm
- **Character board** – on each show's Characters tab: everyone in rows by score, for all time or any season, with who went up or down since the season before; drag someone to another row to change their rating. *★ Rate* opens a season with 1–10 buttons for the whole cast that save as you tap, *Over time* shows everyone at once (portrait, then one coloured bar through the seasons they were in; tap a season to sort by it), and *Graph* compares up to six characters as lines
- **Lists & Awards** – ranked lists and collections (create, edit, reorder, delete) and the All-Time / yearly awards
- **Stats** – rating distribution, genres, strongest and weakest seasons, best episodes overall, averages by episode type and "changed my mind" rewatches
- **Quick logging** – *Up next* on Home and *✓ Log episode* on each show: pick the episode, tap a rating, done
- **Rewatches** – log an episode or season again; the old rating and review stay in its history
- **Episode tags** – premiere / finale are added by themselves, plus your own tags (bottle episode, filler, musical…); filter by tag in the Diary and on show pages
- **Best of** – each show's top and bottom 10 episodes, kept up to date from your ratings
- **Year in review** – your year in numbers, month by month, best and worst episodes, characters of the year
- **Compare** – two shows or two characters head to head, season by season
- **TMDB** – with your own TMDB key (entered in the app under More → TMDB, never stored in this repo): fill missing posters, banners, the cast of shows without characters, and episode titles (actor photos only where nobody has a picture of the character, never for cartoons); browse TMDB pictures in the Pictures window; search TMDB when adding a show. Only works in this GitHub version — Claude-hosted pages can't reach other sites.
  *This product uses the TMDB API but is not endorsed or certified by TMDB.*
  Anime characters come from [AniList](https://anilist.co), TV characters from [TVmaze](https://www.tvmaze.com) (CC BY-SA).

Everything can be edited in the app (add shows, seasons, episodes, characters, awards, pictures).

## Sync

Sign in under **☁ Sync** to keep phone and computer in sync — same Supabase account as the
Book Diary and Video Game Diary (if you're signed in there on a device, you're signed in here too).
It's local-first: changes save on the device right away and sync in the background; each show,
plus one row for awards/collections, is its own `series:` row in `diary_items`. If phone and computer
both changed the same show, the two are put together (each device remembers what it last agreed on);
only when both changed the very same thing does the newer one win. Pictures you add are uploaded to the shared `diary-photos` storage.
A device that has never synced doesn't overwrite your account with the imported starting data.
**Export backup** / **Import backup** still work as a manual safety copy.

## Rebuilding from the spreadsheets and journals

The app's starting data is imported from my Excel lists and Word journals. To rebuild it:

1. Put the source files in an `input/` folder (not committed):
   `The_TV_List.xlsx`, `Current_Shows.xlsx`, `Sci_Fi_List.xlsx`, `Horror_Mystery_Lists.xlsx`,
   `Thriller_List.xlsx`, `Fantasy_List.xlsx`, `Cartoon_List.xlsx`, `Drama_Sitcom_List.xlsx`,
   `TV_Journal_2024.docx`, `TV_Journal_2025.docx`, `Current_Shows.docx`, `Not_Airing_atm.docx`,
   `Offscreen.docx`, `Deep_Dives.docx`, and for the anime `animelist.xml` (my MyAnimeList export)
   plus `mal_lookup.json` (English titles, posters, genres and related seasons from MyAnimeList)
   and `characters.json` (main characters and pictures from AniList and TVmaze)
2. Install the Python packages: `pip install openpyxl python-docx pillow`
3. From the repository root run:

   ```
   mkdir -p build
   python tools/extract_xlsx.py   # ratings, characters, rankings, awards, posters, cell comments
   python tools/extract_docx.py   # reviews, character breakdowns, story arcs, pictures
   python tools/merge.py          # merge, normalise names, write the "please check" list
   python tools/anime.py          # add the MyAnimeList anime (skipped if those files are missing)
   python tools/chars.py          # add the characters to shows without any (skipped if the file is missing)
   python tools/build.py          # src/template.html + data -> index.html
   ```

Notes on the import:
- *The TV List* wins when files disagree; then *Current Shows*; then the genre lists.
- Episode reviews come from the Excel cell comments (first line `Title:` becomes the episode title).
- Show name spellings are unified in `tools/names.py` (add new shows/aliases there).
- Edits made inside the app are kept when the app is rebuilt with new data: new episode titles
  and reviews are filled in around them.

The app's code lives in `src/template.html`.
