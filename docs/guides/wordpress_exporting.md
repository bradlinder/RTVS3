# WordPress Exporting & Setup Guide

This guide details how to configure RTVS3 to publish story drafts, podcast enclosures, and YouTube embeds directly to your WordPress website.

---

## 1. Creating a WordPress Application Password

To communicate securely with your WordPress site without sharing your master account password, RTVS3 uses standard **WordPress Application Passwords**.

### Step-by-Step in WordPress:
1. Log in to your WordPress admin dashboard (e.g., `https://yoursite.com/wp-admin`).
2. Navigate to **Users > Profile** (or click your name in the top right corner).
3. Scroll down to the **Application Passwords** section.
4. In the **New Application Password Name** field, type a label such as `RTVS3 Desktop` or `Story Segmenter`.
5. Click **Add New Application Password**.
6. WordPress will display a 24-character generated password formatted with spaces (e.g., `abcd efgh ijkl mnop qrst uvwx`).
7. **Copy this password immediately** (WordPress only displays it once).

> **Tip:** Application Passwords can be revoked at any time from your WordPress profile without changing your primary WordPress login password.

---

## 2. Entering Credentials in RTVS3

You can save your WordPress credentials in preferences so you only need to enter them once:

1. In RTVS3, go to **Settings > Preferences...** (or press **Ctrl+P** / **Cmd+P** on macOS).
2. Click the **WordPress** tab on the left.

![WordPress Preferences Credentials](../images/wordpress_preferences_credentials.png)

3. Fill in your details:
   - **Site URL**: The full web address of your WordPress homepage (e.g., `https://example-news-station.com`). Both `https://` and trailing slash variations are handled automatically.
   - **Username**: Your WordPress administrative or author username (e.g., `newsroom_editor`).
   - **App Password**: Paste the 24-character password generated in Step 1.
4. Click **Test Connection**. RTVS3 contacts your site's REST API. When successful, your site title and authenticated user permissions are confirmed.
5. Click **Save Preferences**.

---

## 3. Opening WordPress Export & Choosing a Workflow Mode

When starting a backfill project from an older episode—or after segmenting a new broadcast—you can begin in two ways:

- **Starting a Backfill Project from the File Menu (`File > Open > From Existing WordPress Post...`)**:
  1. Go to **File > Open > From Existing WordPress Post...**. For already-uploaded YouTube video shows, choose **File > Open > From YouTube Video...** (**Ctrl+Alt+Y**), which also supports linking an existing WordPress post for Update Mode.
  2. Paste an existing WordPress episode URL or a direct `.mp3` URL and click **Fetch Info** to preview its Post ID, original publication date, and detected MP3 enclosure.
  3. Choose whether to **Download and load MP3 from WordPress episode / URL** (stored in the **Managed Remote Media Cache** with an automatic size limit and 1-click project re-download) or **Use local audio file from computer** (`Browse...`), then click **Load Episode**. RTVS3 loads the audio and pre-configures your project in **Update Existing Episode & Backfill Stories** mode with the episode's original date, title, authors, categories, and preserved excerpt.
  4. After exporting to WordPress, cached remote downloads are marked as exported so older exported files are cleaned up first if the cache fills up, and the completion dialog offers an optional **Free Cached Media** button if you want to reclaim disk space immediately.
- **Opening the WordPress Export Panel (`Ctrl+E` / `File > Export & Publish...`)**:
  1. Press **Ctrl+E** (or go to **File > Export & Publish...**).
  2. In the compact single-row **Export To:** bar at the top, select **WordPress Draft Post**.

![WordPress Content Tab](../images/wordpress_export_content_tab.png)

### Choosing Workflow Mode:
At the top of the WordPress panel, use the slim **Workflow Mode** bar (which also displays a compact live status pill such as `Post #2596 · Transcript Only` when linked to an existing post):
- **Create New Episode & Stories (Default)**: Creates new WordPress posts (defaulting to **Draft** status) for your episode and/or selected stories.
- **Update Existing Episode & Backfill Stories**: Updates an existing episode page in-place by URL without changing its permalink slug, Post ID, or **Published** status. Switching to this mode without a URL automatically focuses the **Update & Schedule** tab so you can paste the post URL immediately.

### Choosing Export Scope:
In the inline **Export Scope** dropdown right below the **Export To:** bar, choose which posts you want to generate:
- **Custom Selection**: Opens the checkable **Items to Export:** sidebar on the left (**Full Episode** at the top plus every segment, with live `(X of Y)` counts and **Select All** / **Clear** controls). Check any combination—such as the Full Episode plus a chosen subset of segments—to export them in one pass with automatic parent-episode cross-linking and a filtered Table of Contents.
- **All Segments**: Generates separate draft posts for every detected segment.
- **Full Episode**: Generates one post containing the complete episode transcript.
- **Full Episode & All Segments**: Generates one master episode post plus individual segment posts.

### Multi-Show Switching with Unified Show Profiles:
If you publish multiple shows to WordPress, configure **Show Profiles** under **Settings > Preferences... > Show Profiles** (or click **Manage...** beside the **Show Profile:** dropdown at the top of the Unified Export Center). Selecting a Show Profile applies only the fields configured in that profile—such as default WordPress **Categories**, **Default Tags**, **Authors**, **Podcast Episode** toggle, and **Podcast Feed**, alongside your show's MP3 quality and ID3 Show Preset—while leaving blank fields untouched so rotating hosts and episode-specific details are never overwritten.

---

## 4. Customizing Individual Post Details Across the 5 Tabs

Select any post in the left-hand **Posts to Export:** list (or in the shared **Items to Export:** sidebar when **Custom Selection** is active). The divider between the post list and the editor pane is an expandable splitter that you can drag to widen the sidebar.

Configure each post across the 5 editor tabs:

### Tab 1: Post Content
- **Post Title**: The headline of the WordPress draft post.
- **Post Excerpt / Teaser**: A concise summary of the segment used for article previews, RSS feeds, and social cards. Click **Generate from Story** to automatically extract a snippet (≤55 words) from the transcript.
- **Custom Notice / Disclaimer**: An optional notice (e.g., *"This segment aired on Radio One on Nov 4"*) prepended or appended to the article.
- **Offline Spellcheck**: Title, Excerpt, and Custom Notice fields underline unrecognized words automatically; right-click any flagged word for suggestions, **Add '<word>' to Glossary**, or **Ignore (This Session)** (Glossary terms and confirmed project speakers are allowlisted).

### Tab 2: Authors & Taxonomy

![WordPress Authors & Taxonomy Tab](../images/wordpress_export_taxonomy_tab.png)

- **Authors**: Search, filter, and check registered **WordPress Users** and **PublishPress Guest Authors** to assign bylines (you can mix WordPress Users and Guest Authors cleanly on the same post). When updating an existing post, checking one or more authors overwrites the post's existing authors, whereas leaving Authors unchecked preserves the authors already assigned on WordPress.
- **Categories**: Search, filter, and assign one or more WordPress categories (e.g., *News*, *Interviews*, *Local*). When editing a segment, check **Apply to all stories (excludes Full Episode)** to copy your selected categories across every segment without altering the Full Episode's categories.
- **Default Tags (via Show Profiles)**: Tag names configured in a **Show Profile** are automatically matched against your site's existing WordPress tags (`/wp/v2/tags`)—creating any missing tags when your account has permission—and attached when creating or fully updating posts.

### Tab 3: Media

![WordPress Media Tab](../images/wordpress_export_media_tab.png)

- **Featured Image, Caption & Alt Text**: Choose **YouTube default thumbnail** (available whenever a YouTube video is attached), **Grab frame from video**, **Select custom image file...**, or **None**, and optionally set an image **Caption** and **Alt Text** (with offline spellcheck and bulk apply across posts).
  - **YouTube-Source Defaults**: When your project was imported from a YouTube video, **Full Episode** defaults to **YouTube default thumbnail** (fetched and cached locally) and individual **segments** default to **Grab frame from video** at a representative frame strictly inside each segment's time range—captured automatically during export even if you do not visit each segment's **Media** tab. Any manual override (custom image, scrubbed frame, or **None**) is preserved.
- **YouTube Video Link**: Paste a YouTube watch link, short link, or studio URL.
  - **Automatic Segment Inheritance**: YouTube-imported projects—and projects with **Apply this YouTube URL to the full episode and all stories** enabled—automatically inherit the project's YouTube video embed at each segment's start timestamp on individual segment pages (including newly detected segments) unless explicitly cleared.
  - **Context-Aware Auto-Dimming**: Controls automatically dim when the URL field is empty and illuminate as soon as a valid video link is detected.
  - **Stop Video at Story End**: When checked, the embedded player automatically pauses playback when the segment concludes.
  - **Embed Placement**: Choose whether the responsive 16:9 player appears at the **Top** (above transcript) or **Bottom** (below transcript).
- **Include Audio Files**:
  - For radio and audio projects, checking this extracts a 128 kbps MP3 cut and uploads it to the WordPress Media Library.
  - For video shows, this defaults to unchecked because the YouTube embed already provides full audio.
  - **Apply Audio Fades**: Automatically rendered on the MP3 cut if audio inclusion is enabled.
- **Podcast Enclosure**: Check this to format the audio upload with Castos or standard RSS podcast enclosures so aggregator plugins detect the episode.

### Tab 4: Publishing & Formatting

![WordPress Publishing & Formatting Tab](../images/wordpress_export_publishing_tab.png)

- **Transcript Languages**: Select your primary spoken language and choose any translated languages to append to the post draft.
- **Episode Cross-Linking**: Automatically insert clean, soft-styled footer cards linking the Full Episode post (**Stories in this Episode** with monospace timestamp pills) and individual story posts (**Listen to Full Episode →**). The neutral translucent card styling adapts cleanly to both light and dark WordPress themes.

### Tab 5: Update & Schedule

![WordPress Update & Schedule Tab](../images/wordpress_export_update_schedule_tab.png)

- **Existing Post URL**: Paste an existing WordPress post URL or numeric Post ID, then click **Fetch Post Info** to link it (or **Download & Load Episode MP3** to pull its audio into the project).
- **Update Scope** *(when updating an existing post)*:
  - **Full Post (Content, Title & Metadata)**: Updates the full post body, title, excerpt, taxonomy, and optional audio replacement.
  - **Update Transcript Only (Keep Title, Audio & Metadata)**: Skips image and audio uploads, replaces only the transcript section of the live post, and automatically preserves both leading blocks (audio players, embeds, intro text) and trailing footer blocks (**Stories in this Episode** cards, **Full Episode** back-links, and machine-generated notices) — leaving the post title, excerpt, categories, authors, featured image, publication date, slug, and RSS metadata completely untouched.
  - **Update Audio Only (Keep Title, Transcript & Metadata)**: Uploads a replacement audio file, swaps the audio player URL inside the live post (plus podcast metadata when marked as a podcast episode), and leaves the title, transcript text, and other metadata untouched.
- **Replace Existing Full Episode MP3 & Podcast Metadata**: Automatically synced and locked by **Update Scope** when using **Transcript Only** or **Audio Only**; configurable freely in **Full Post** mode.
- **Publication Date**: Enter a custom date/time (`YYYY-MM-DD` or `YYYY-MM-DD HH:MM`) applied to the Full Episode and all Stories, or leave blank for the current time. Auto-fills with the fetched episode's original date in Update mode.
- **Full Episode / Stories Status**: Choose `Draft` or `Published` independently (defaults to **Published (Keep Live)** for Full Episode in Update mode and **Draft** for Stories). When a live Full Episode links to draft stories in its *Stories in this Episode* card, RTVS3 assigns clean story slugs and canonical `{site_url}/{slug}/` links instead of temporary `?p=` URLs.

---

## 5. Left-Hand Post List Prefix Indicators & Tooltips

In the **Posts to Export:** list, compact prefix tags appear immediately after the story number so you can verify each post's configuration at a glance, even when the sidebar is narrow:

![WordPress Post List Badges](../images/wordpress_posts_list_badges.png)

- **`[YT]`**: A responsive YouTube embed with story timestamps is attached.
- **`[Pod]`**: Podcast RSS enclosure tags are configured.
- **`[A]`**: An MP3 audio cut will be uploaded.
- **`[Img]`**: A featured image (YouTube default thumbnail, video frame grab, or custom image file) will be uploaded.
- **Example**: `Story 1 [YT, Img]: Demonstrators push for more funding...`
- **Hover Tooltips**: Hover your mouse over any post in the list to view a multi-line tooltip detailing exact start/end timecodes, author names, and category tags.
- **Resizable Sidebar**: Drag the vertical splitter bar between the post list and the editor tabs to expand or shrink the sidebar.

---

## 6. Uploading Drafts or Updating Existing Episodes on WordPress

Click **Export to WordPress Drafts...** (or **Update Episode & Export Story Drafts...** in Update mode) at the bottom of the dialog:
- In **Create New Episode & Stories** mode, RTVS3 authenticates via the WordPress REST API and creates **Draft** posts (or uses your selected status and optional **Publication Date**) so your editorial team can review them before publishing.
- In **Update Existing Episode & Backfill Stories** mode, RTVS3 updates the existing Full Episode post in place—keeping its original URL, **Published** status, MP3 file, and Seriously Simple Podcasting feed metadata untouched while moving original page text into the **Excerpt**—and creates backdated Story drafts with their own segmented MP3 cuts and transcripts.
- When upload completes, the summary lists every created or updated Post ID, status, and link.
