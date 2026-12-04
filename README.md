# Unusual Clipper: The Complete Guide

**Who this is for:** anyone who needs to collect funny clips for the yearly **Try Not To Laugh (TNTL)** slideshow. You do **not** need to be technical. Every step is written out, including how to open the tools Windows already has.

**What the tool does:** the [UnusualVideos YouTube channel](https://www.youtube.com/c/UnusualVideos) posts compilation videos. Each compilation's description lists links to the *original* clips (Instagram, TikTok, YouTube Shorts and so on). Unusual Clipper reads that list and downloads every original clip for you, in good quality, as `.mp4` files. If an original has been deleted, is private, or needs a login, the tool skips it and writes it to a list. It never tries to guess or cut the clip out of the compilation.

**Works on:** Windows 10 and Windows 11 only.

---

## The whole yearly process at a glance

1. Download the Unusual Clipper package from the shared Google Drive folder and unzip it (**Part 1**).
2. Run it and paste in links to UnusualVideos compilations (**Part 2**).
3. Watch the downloaded clips and pick your favourites (**Part 3**).
4. Upload ONLY the favourites to a folder named **Submission YEAR** in the Google Drive (**Part 4**).
5. Make a copy of last year's TNTL slideshow and change the challenges (**Part 5**).
6. Use the custom **Try Not To Laugh** menu at the top of the slideshow to fill it with your clips automatically (**Part 6**).

---

## Part 1: Get the program

### 1.1 Download it from Google Drive

1. Open the shared Google Drive folder you were given.
2. Find the file **UnusualClipper.zip**.
3. Right-click it and choose **Download**.
4. Google Drive may show a window saying **"Google Drive can't scan this file for viruses"** (this appears for any large file). Click **Download anyway**.
5. The file lands in your **Downloads** folder.

### 1.2 Unblock the zip file (one-time, takes 10 seconds)

Windows sometimes refuses to run programs from files downloaded from the internet. This step prevents that.

1. Open **File Explorer** (the yellow folder icon on the taskbar, or press the **Windows key + E**).
2. Click **Downloads** on the left.
3. Right-click **UnusualClipper.zip** and choose **Properties**.
4. At the bottom of the window, if you see a tick box named **Unblock**, tick it, then click **OK**. (If you don't see it, skip this step.)

### 1.3 Unzip it ("Extract All")

> **Important:** you must unzip the file. If you double-click the program while it is still inside the zip, it will not work.

1. Right-click **UnusualClipper.zip**.
2. Choose **Extract All...**
3. Click **Extract**.
4. A normal folder named **UnusualClipper** opens. Inside you should see:
   - **UnusualClipper.exe**: the program
   - **tools**: a folder with helper programs. **Do not delete or move it.**
   - **urls.txt**: optional place to list links
   - **README.md**: this guide

Keep **UnusualClipper.exe** and the **tools** folder together. You can move the whole **UnusualClipper** folder anywhere you like, such as your Desktop or Documents.

### 1.4 The first time you run it: "Windows protected your PC"

The first time you open **UnusualClipper.exe**, Windows may show a blue window titled **Windows protected your PC** ("Microsoft Defender SmartScreen prevented an unrecognized app from starting"). This is normal for small homemade programs that Microsoft has not seen before. It does not mean the program is dangerous.

1. Click the words **More info** (do not click "Don't run").
2. A new button called **Run anyway** appears. Click it.

You only have to do this once.

If your antivirus program (for example Norton, McAfee or Avast) blocks the file, add the **UnusualClipper** folder as an exception, or ask whoever owns the Drive folder for help.

---

## Part 2: Download the clips

### 2.1 Find compilation links on YouTube

1. Go to the channel: **https://www.youtube.com/c/UnusualVideos**
2. Click **Videos**.
3. Open a compilation you want clips from (they are named like *UNUSUAL MEMES COMPILATION V401*).
4. Copy the link from your browser's address bar (click the bar, press **Ctrl + C**). A share link such as `https://youtu.be/XXXXXXXXXXX?si=...` works too.

Tip: you can collect several compilations. You will paste them all in one go.

### 2.2 Run the program

1. Open the **UnusualClipper** folder and double-click **UnusualClipper.exe**.
2. A black window opens. This is normal. It is the program.
3. It checks for updates for a few seconds (this needs internet), then asks you to paste links:

   ```
   Paste your YouTube compilation link(s) below, one per line.
   When you are finished, press Enter on an empty line to start.

     Link:
   ```

4. Paste a link (**Ctrl + V**, or right-click in the window) and press **Enter**.
5. Paste the next link and press **Enter**. Repeat for every compilation.
6. When you have pasted them all, press **Enter** on an empty line.
7. It shows where the clips will be saved:

   ```
   Your clips will be saved to:
      C:\Users\YourName\Downloads\UnusualClipper Output
   Press Enter to use this folder, or paste a different folder path:
   ```

   Press **Enter** to accept, or paste a different folder path. The program remembers your choice for next time.
8. Wait. It downloads every clip and shows its progress. A full compilation usually takes a few minutes.
9. When you see **ALL DONE**, the folder with your clips opens automatically. Press **Enter** to close the black window.

**You can stop and carry on later.** If you close the window or lose internet, just run the program again with the same links. It remembers what is finished and skips it.

### 2.3 Other ways to give it links (optional)

- **urls.txt:** open **urls.txt** (in the UnusualClipper folder) with Notepad, add one link per line, and save. Next time you run the program it will say "Found N link(s) in urls.txt" and ask **Use these links? [Y/n]**. Press **Enter** to use them.
- **Command line:** power users can run `UnusualClipper.exe LINK1 LINK2` or `UnusualClipper.exe -f urls.txt`. Run `UnusualClipper.exe --help` to see all options.

### 2.4 What you get

Inside the output folder:

```
UnusualClipper Output\
  UNUSUAL_MEMES_COMPILATION_V401_O_iHTXgZre8\    <- one folder per compilation
    001_Video_by_somecreator_ABC123.mp4
    002_Video_by_anothercreator_DEF456.mp4
    ...
  failed_clips.csv                               <- the list of clips that could not be downloaded
  state.json                                     <- progress memory (ignore this file)
```

- The number at the start of each file name is the clip's order in the compilation's description.
- All clips are `.mp4`, up to 1080p.
- **failed_clips.csv** opens in Excel or Google Sheets. It lists clips that were skipped, with the reason (for example *"This content isn't available to everyone"*). This is normal. Typically a handful per compilation are deleted, private or login-only. The tool never makes up a replacement. If a clip you really want is in this list, see **Part 7.2**.

---

## Part 3: Pick your favourites

1. Open the compilation folder(s) in File Explorer.
2. Double-click clips to watch them in the Windows video player. (Use the **Details** or **Large icons** view in File Explorer to see thumbnails.)
3. Delete any videos that aren't funny enough, too long, innappropriate, etc.

Only the clips you choose get uploaded in the next step.

---

## Part 4: Upload your picks to Google Drive

The slideshow tool looks for clips in a Drive folder called **Submission YEAR** (for example **Submission 2026**).

1. Open the shared Google Drive folder in your web browser.
2. Look for a folder named **Submission** followed by this year (for example **Submission 2026**).
   - If it does not exist yet, click **New**, then **New folder**, and name it exactly **Submission XXXX**, using the correct year.
3. Open that folder.
4. Drag your clips and **ANY OTHER PICTURES AND VIDEOS YOU WANT** into the browser window. (Or click **New**, then **File upload**, select the clips and click **Open**.)
5. Watch the progress box in the bottom-right corner. **Do not close the tab until every file shows a green tick.** Large clips can take a few minutes.

---

## Part 5: Make this year's slideshow

1. In Google Drive, find **last year's** Try Not To Laugh slideshow (for example **TRY NOT TO LAUGH 2026**), or open the **example template slideshow** here:
   - **Example TNTL Slideshow (with built-in script):** https://docs.google.com/presentation/d/113vUtUrQhKlU6fTVLQrFocI_Zygf8YgZWhHL9ygrE44/edit?usp=sharing
2. Make your own copy (this preserves the built-in Google Apps Script and the **Try Not To Laugh** menu):
   - From Google Drive: right-click the file and choose **Make a copy**.
   - From inside the opened slideshow: click **File** -> **Make a copy** -> **Entire presentation**.
3. Rename the copy for this year (for example **TRY NOT TO LAUGH 2027**).
4. Open your **copy**. Do not edit last year's original.
5. Change the **challenges**:
   - Scroll through the slides and find the challenge slides. Each one has a title in capital letters and the points rules below it, for example:
     - **STAND ON A CHAIR**: The first person gets -3 points. The last 3 people get +1 Point.
     - **PIGGYBACK LAP**: Make one full lap around the room with a partner on your back.
   - Click on the text, then type the new challenge name and its point rules.
   - Leave the rules slides at the start alone unless the rules really have changed.

---

## Part 6: Fill the slideshow with your clips (automatic)

The slideshow has a custom menu in the menu bar at the very top of the page, named **Try Not To Laugh** (next to *Help*). It builds the video slides for you from the clips in your **Submission YEAR** folder.

1. Open your copy of the slideshow.
2. Click **Try Not To Laugh** in the menu bar at the top.
3. Click **Clear Placed Media** to remove existing media.
4. Choose or confirm the **Submission YEAR** folder when asked: **[FOLDER PICKING STEP]**.
5. Click **Fill With Random Videos**, **Fill With Random Images**, or **Fill With Random Media** for both images and video.
6. If Google asks you to give the script permission the first time (a window titled "Authorization required"), click **Continue**, choose your Google account, then **Allow**. It may also show "Google hasn't verified this app". Click **Advanced**, then **Go to (project name)**.
7. Wait for the "finished" message, then scroll through the slides to check that every clip appears in its slide.
8. Press **Present** (top right) and click through the show to check that the videos play and the challenges are in the right places.

---

## Part 7: Troubleshooting

### 7.1 General problems

| What you see | What to do |
|---|---|
| The black window flashes and disappears | Open **PowerShell** (see Part 8.1), type the path to the program and press Enter to see the message. Or make sure you **unzipped** the folder (Part 1.3). |
| *"FFmpeg was not found"* or *"yt-dlp was not found"* | The **tools** folder must sit right next to **UnusualClipper.exe**. Re-extract the zip and do not move the .exe on its own. |
| *"Windows protected your PC"* | Click **More info**, then **Run anyway** (Part 1.4). |
| Missing-DLL / "VCRUNTIME140.dll" error | Install the free **Microsoft Visual C++ Redistributable (x64)** from Microsoft: search for "Microsoft Visual C++ Redistributable latest supported download", download the **X64** file and run it. |
| Lots of clips say "This content isn't available" | Those originals are deleted, private or restricted. This is normal for a few clips. For login-only Instagram clips see Part 7.2. |
| Every download suddenly fails | The websites change often. Make sure you are online. The program updates its downloader on every start. If it still fails, see Part 9. |
| It stopped halfway | Run it again with the same links. It resumes where it left off. |
| Nothing happens when I paste | In the black window, **right-click** pastes the clipboard. Also try **Ctrl + Shift + V**. |

### 7.2 Optional (advanced): recover login-only Instagram clips

Some Instagram reels only download if you are logged in. You can give the program a **cookies.txt** file so it acts as your logged-in browser.

> **Security warning:** a cookies file gives access to your Instagram account. **Never share it, never upload it to Google Drive, and delete it when you are done.** Strongly consider using a separate, throwaway Instagram account for this.

1. In Chrome, Edge or Firefox, install a "cookies.txt" export extension, for example **Get cookies.txt LOCALLY**. Only install it from your browser's official extension store.
2. Log in to **instagram.com** in that browser.
3. Open the Instagram tab, click the extension's icon and export the cookies for **instagram.com**. Save the file as exactly **cookies.txt**.
4. Put **cookies.txt** in the **UnusualClipper** folder, next to **UnusualClipper.exe**. (The program also finds it inside your output folder.)
5. Run the program again with the same links. It says "Using cookies file" and retries the clips it skipped earlier. (If a clip was already listed as done it is skipped; the others are tried again.)
6. Delete **cookies.txt** when you finish.

---

## Part 8: Basics for complete beginners

You do **not** need any of this for the normal process above. It is only needed for the "advanced" sections below.

### 8.1 How to open PowerShell

Pick one of these:

- Press the **Windows key**, type **PowerShell**, and press **Enter**.
- Right-click the **Start** button (Windows logo) and choose **Terminal** or **Windows PowerShell**.
- To open it **inside a folder**: open the folder in File Explorer, click on the address bar at the top (where the folder path is), type `powershell` and press **Enter**.

A blue or black window opens with a line ending in `>`. You type commands after it and press **Enter**.

### 8.2 How to copy a folder path

Open the folder in File Explorer, click in the address bar at the top, press **Ctrl + C**. To paste in PowerShell: right-click in the window.

---

## Part 9: Keeping it working (updates)

Sites such as Instagram change often, which can break downloaders. This tool handles it in two ways:

1. **Automatic:** every time you start it, it checks (needs internet) whether its downloader (`yt-dlp`) has a newer version and updates itself.
2. **Manual:** if downloads still fail, download a fresh **yt-dlp.exe** from https://github.com/yt-dlp/yt-dlp/releases/latest and replace the one in the **tools** folder. If the problem persists, ask the person who maintains the Drive folder to rebuild the package (see Part 11).

---

## Part 10: Advanced: run from source code (needs Python)

Most people never need this. The **UnusualClipper.exe** package above does the same job without installing anything. Use this only to edit or test the code.

### 10.1 Install Python

1. Open https://www.python.org/downloads/ in your browser.
2. Click the big yellow **Download Python 3.x** button (version 3.11 or newer).
3. Run the downloaded installer.
4. **Very important:** on the first screen, tick **Add python.exe to PATH** at the bottom, then click **Install Now**.
5. When it says "Setup was successful", click **Close**.
6. Open a **new** PowerShell window (see Part 8.1) and check it:

   ```powershell
   python --version
   ```

   It should print something like `Python 3.12.4`.

   If it says *"Python was not found; run without arguments to install from the Microsoft Store"*, Windows is using a fake placeholder. Either re-run the Python installer and tick **Add python.exe to PATH**, or open **Settings > Apps > Advanced app settings > App execution aliases** and switch **off** the two entries named **python.exe** and **python3.exe**, then open a new PowerShell window.

### 10.2 Install FFmpeg (the video converter)

In PowerShell:

```powershell
winget install Gyan.FFmpeg
```

Close PowerShell and open a new one, then check it with `ffmpeg -version`. (No `winget`? Download an FFmpeg "essentials" build from https://www.gyan.dev/ffmpeg/builds/ and either add it to PATH or pass `--ffmpeg-path`.)

### 10.3 Get the source code and set up the project

The source code lives on GitHub: **https://github.com/japressley8/unusual-clipper**

1. Download the code:
   - **With Git:** open PowerShell where you want the folder (e.g. Desktop) and run:
     ```powershell
     git clone https://github.com/japressley8/unusual-clipper.git
     cd unusual-clipper
     ```
   - **Without Git:** open https://github.com/japressley8/unusual-clipper in your browser, click **Code** -> **Download ZIP**, unzip it, and open PowerShell **inside that folder** (Part 8.1, third option).
2. Run these commands one at a time:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

   If activation says *"running scripts is disabled on this system"*, run this once, answer **Y**, then try again:

   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
   ```

   After activation, `(.venv)` appears at the start of the PowerShell line.

### 10.4 Run it

```powershell
python unusual_clipper.py                       # interactive prompt
python unusual_clipper.py "https://www.youtube.com/watch?v=VIDEO_ID"
python unusual_clipper.py -f urls.txt
python unusual_clipper.py --help
```

Each time you open a new PowerShell window, run `.\.venv\Scripts\Activate.ps1` again before using the commands above.

---

## Part 11: Maintainers: updating the code and rebuilding the package

Do this whenever `unusual_clipper.py` changes, or after a long time (to refresh the bundled tools).

1. Get the latest code from GitHub (**https://github.com/japressley8/unusual-clipper**) and complete **Part 10** once (Python, project, `.venv`). If you already cloned the repo earlier, run `git pull` first.
2. Open PowerShell in the project folder and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
   ```

   Add `-Refresh` to re-download the newest `yt-dlp.exe` and FFmpeg.
3. The script builds `UnusualClipper.exe` with PyInstaller, adds the **tools** folder (yt-dlp, FFmpeg, ffprobe), the guide and a sample `urls.txt`, and creates **release\UnusualClipper.zip**.
4. Upload **release\UnusualClipper.zip** to the shared Google Drive folder (replace the old one).
5. Test the new zip yourself before sharing it: extract it, double-click the program, and download two or three clips.

How it is built, in brief: `UnusualClipper.exe` is a small program that runs the standalone **yt-dlp.exe** (for reading descriptions and downloading) and **ffmpeg.exe** (for converting clips to H.264/AAC `.mp4`, using your NVIDIA graphics card automatically when available). It only downloads originals. There is no scene detection or slicing.

---

## Quick reference

| I want to... | Do this |
|---|---|
| Download clips | Double-click **UnusualClipper.exe**, paste links, press Enter on a blank line |
| Find the clips | `Downloads\UnusualClipper Output\` (opens automatically at the end) |
| See what failed | Open **failed_clips.csv** in the output folder |
| Resume after a stop | Run it again with the same links |
| Upload picks | Drive > **Submission YEAR** folder > drag and drop |
| Make the slideshow | Copy last year's TNTL (or the [example template](https://docs.google.com/presentation/d/113vUtUrQhKlU6fTVLQrFocI_Zygf8YgZWhHL9ygrE44/edit?usp=sharing)), change challenges, use the **Try Not To Laugh** menu |
| Channel link | https://www.youtube.com/c/UnusualVideos |
| Source code (GitHub) | https://github.com/japressley8/unusual-clipper |
