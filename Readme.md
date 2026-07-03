# Description

This project automates the creation of anki cards as much as it is possible, from youtube videos.

Those youtube videos are driving theory test questions, and the anki cards are html pages, formatted to be well readable on phones.

The program extracts needed images, sounds and texts from each video. Each data is then given in batch to anki, and anki creates cards from them.

Some informations are too complicated to automate, such as the exact moments in the video to where we want to extract each information, so helpers have been built to ease user work.


# Roadmap
- [x] 1. ~~Test program bricks :~~
  - [x] ~~Extract useful image parts from full screenshots~~
  - [x] ~~OCR (text recognition in image)~~
  - [x] ~~Help associate each screenshot to an arrangement type~~
  - [x] ~~Create anki import data with python~~
- [x] 2. ~~Make a first working workflow :~~
  - [x] ~~Pictures extractions~~
  - [x] ~~Arrangement type selection helper~~
  - [x] ~~OCR (question and options)~~
  - [x] ~~Good answers recognition~~
  - [x] ~~Anki data generation~~
  - [x] ~~Save pictures in anki data folder~~
- [x] 3. ~~Improve cards style (with CSS)~~
- [x] 4. ~~Extract audio explainations~~
- [x] 5. ~~Iterate workflow on all youtube videos of the playlist~~
- [x] 6. ~~Refactor and clean code~~
- [x] 7. ~~Rewrite all texts in code in english~~
- [x] 8. ~~Improve timestamps recording with better interaction in tkinter~~
- [ ] 9. Improve timestamps accuracy (`vlc.MediaPlayer.get_time()` is only accurate to about 0.5s)
- [ ] 10. Make anki cards interactive ?
- [x] 11. ~~Save temporary images and audios in debug folder, to check if it's working properly~~
- [x] 12. ~~Cut option images so that they don't include "A ." or "B. "...~~


# Bonus
- [ ] 1. Create a python package that facilitate infos extraction from youtube videos
