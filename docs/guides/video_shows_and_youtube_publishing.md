# Video Shows & YouTube Publishing Guide

This guide walks through the end-to-end workflow for transcribing, segmenting, and publishing video shows to WordPress with responsive, timestamp-synchronized YouTube video embeds.

---

## 1. How the Workflow Works

Uploading multi-gigabyte video files directly to a WordPress server can quickly exhaust web host storage and slow down playback. RTVS3 avoids that with a three-part workflow:

1. **Process Locally**: Open your high-resolution video file (`.mp4`, `.mov`, `.mkv`, `.webm`)—or pull an already-uploaded YouTube video—on your computer for fast transcription, speaker detection, timeline scrubbing, and segment editing.
2. **Host Video on YouTube**: Upload the full episode to YouTube (public, unlisted, or scheduled).
3. **Auto-Embed Segments in WordPress**: Paste the YouTube link into the WordPress export panel, and RTVS3 automatically adds a responsive 16:9 video player to every segment post, pre-set to start and stop at that segment's exact timestamps.

---

## 2. Step-by-Step Workflow

### Step 1: Open Your Video Media (Local File or Existing YouTube URL)
- **Local Video**: Drag and drop your video file directly onto the timeline or press **Ctrl+O** (**File > Open > Media File...**).
- **Existing YouTube Video (Back-Catalog Workflow)**: Go to **File > Open > From YouTube Video...** (**Ctrl+Alt+Y**), paste any YouTube URL, click **Fetch Info**, pick a resolution (default **1080p MP4** for sharp screenshots), and click **Download & Open**.
  - `yt-dlp` installs and updates automatically on demand and uses RTVS3's bundled FFmpeg to merge streams into MP4.
  - For unlisted, scheduled, or bot-checked videos, expand **Advanced (Browser Cookies & yt-dlp)** to read cookies from Chrome, Edge, Firefox, or Brave.
  - If the video already has YouTube chapters, check **Import YouTube chapters as initial story markers** to pre-seed your segments.
  - Downloaded files are stored in the **Managed Remote Media Cache** (default 10 GB automatic size limit, adjustable under **Tools > Media & Cache Maintenance > Manage Cached Remote Media...**). Your YouTube URL is pre-filled automatically for WordPress export (inherited across the Full Episode and all individual segments, with Featured Images defaulting to **YouTube default thumbnail** for the Full Episode and an in-bounds video frame for each segment).
- RTVS3 automatically generates a timeline waveform and a video thumbnail filmstrip. Adjust **Thumbnail Density** (**Standard (2 per min)**, **Detailed (4 per min)**, **High (8 per min)**, or **Extra High (16 per min)**) in **Settings > Preferences... > Playback & Timeline**, or right-click anywhere on the timeline to choose **Regenerate Video Thumbnails** or **Regenerate Waveform**.
- Press **Ctrl+Shift+V** (**View > Timeline > Video Preview Window**) to open the resizable floating video preview window.

### Step 2: Transcribe, Diarize & Detect Segments
1. Click **Transcribe Audio...** (**Ctrl+T**) or use the Multi-Stage Pipeline (**Ctrl+R**) to generate word-level aligned transcripts and speaker turns.
2. Click **Detect Segments...** (**Ctrl+Shift+A**) to open the standalone detection confirmation dialog; click **Adjust Settings...** if you want a one-time override of silence gap, minimum segment length, detection basis, or padding (or check **Save these values as my new defaults**).
3. Review segments on the timeline: zoom in up to 300x, drag boundaries, and adjust audio fades.

### Step 3: Open Unified Export to WordPress
Press **Ctrl+E** (**File > Export & Publish...**) and select the **WordPress Draft Post** radio button from the **Export Destination** bar at the top. Choose **Export Scope > Custom Selection** if you want to check **Full Episode** and/or any specific subset of segments from the **Items to Export:** sidebar.

### Step 4: Configure the "Media" Tab
Select a segment (or your full episode) from the left-hand **Posts to Export:** list (or **Items to Export:** sidebar under **Custom Selection**), then switch to the **Media** tab (Tab 3):

![WordPress Export Media Tab](../images/wordpress_export_media_tab.png)

1. **Review Featured Image**:
   - On YouTube-imported projects, **Full Episode** defaults to **YouTube default thumbnail** (cached locally from YouTube) and individual **segments** default to **Grab frame from video** inside each segment's time range (auto-captured during export even if you don't open every segment's Media tab). You can switch any post to another video frame, a custom image file, or **None**.
2. **Enter or Verify YouTube Video Link**:
   Paste the base URL of your video show (auto-filled and inherited across all segments for YouTube-imported projects or whenever **Apply this YouTube URL to the full episode and all stories** is checked). RTVS3 supports all standard link formats (see [URL Compatibility](#3-youtube-url-compatibility-reference)). Controls automatically illuminate when a valid URL is provided.
3. **Stop Video at Story End**:
   - **Checked (Recommended)**: The YouTube player pauses automatically when the segment concludes, encouraging readers to continue through your article or explore other segments.
   - **Unchecked**: The video starts at the segment's beginning and continues playing the rest of the episode.
4. **Embed Placement**:
   - **Top (Default)**: Inserts the video player above your transcript text, right beneath the post title.
   - **Bottom**: Places the video player below the segment transcript and excerpt.

### Step 5: Review Audio & Podcast Options
For video projects, **Include audio files in WordPress export** defaults to unchecked:
- Because the YouTube video already provides full synchronized audio, extracting and uploading redundant MP3 files is disabled by default to save server bandwidth.
- If audio inclusion is unchecked, **Apply audio fades** is automatically bypassed.
- If you explicitly check audio inclusion on a video file, RTVS3 asks to confirm that you intend to produce a hybrid video + audio podcast post.

### Step 6: Inspect Post Prefix Indicators & Tooltips
In the left-hand **Posts to Export:** list, each item displays compact prefix badges right after the segment label:

![WordPress Post List Badges](../images/wordpress_posts_list_badges.png)

- **`[YT]`**: An active YouTube embed link is configured with timestamp offsets.
- **`[Pod]`**: The post is configured as an audio podcast episode with enclosure tags.
- **`[A]`**: An MP3 audio cut will be uploaded to the WordPress media library.
- **`[Img]`**: A featured image (YouTube default thumbnail, extracted video frame, or custom image file) will be attached.
- **Example**: `Story 1 [YT, Img]: Demonstrators push for more funding...`
- Drag the splitter between the post list and editor tabs to expand the sidebar as desired.
- Hover over any post in the list to view a multi-line tooltip detailing exact start/end timestamps, authors, categories, and embed settings.

### Step 7: Export to WordPress
Click **Export to WordPress Drafts...**. RTVS3 authenticates via the WordPress REST API and creates draft posts for all selected segments.

---

## 3. YouTube URL Compatibility Reference

RTVS3 automatically recognizes video IDs and timestamps across all standard YouTube link formats:

| Link Format | Example Input | Recognized Video ID |
| :--- | :--- | :--- |
| **Standard Watch** | `https://www.youtube.com/watch?v=dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Short Link** | `https://youtu.be/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Embed Link** | `https://www.youtube.com/embed/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Live Stream** | `https://www.youtube.com/live/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **YouTube Short** | `https://www.youtube.com/shorts/dQw4w9WgXcQ` | `dQw4w9WgXcQ` |
| **Studio Edit** | `https://studio.youtube.com/video/dQw4w9WgXcQ/edit` | `dQw4w9WgXcQ` |
| **Link with Existing Time** | `https://youtu.be/dQw4w9WgXcQ?t=2m5s` | `dQw4w9WgXcQ` *(start offset computed)* |
| **Raw 11-Char ID** | `dQw4w9WgXcQ` | `dQw4w9WgXcQ` |

---

## 4. Responsive 16:9 WordPress Embeds

When exporting to WordPress, RTVS3 inserts a responsive 16:9 YouTube player block directly into each post:
- **Works with Unlisted & Scheduled Videos**: Standard WordPress auto-embeds often fall back to a plain link when a video is still unlisted or scheduled; RTVS3's embed renders reliably before the video goes public.
- **Mobile-Friendly Sizing**: Maintains a true 16:9 widescreen aspect ratio on phones, tablets, and desktops without requiring extra theme CSS or plugins.
- **Channel-Focused Related Videos**: Restricts end-of-clip related videos to your own YouTube channel rather than outside channels.

---

## 5. Saving Default YouTube Embed Settings

To avoid re-selecting your preferred embed options on every export, go to **Settings > Preferences...** (**Ctrl+P** / **Cmd+P** on macOS), open the **WordPress** tab (or the **YouTube** tab), and set:
- **Default Stop Video at Story End**
- **Default Embed Placement (Top vs. Bottom)**
