# Your website + private admin dashboard (Decap CMS)

You can now edit your whole website at **https://appau.thebrandifi.com/admin/** without touching any code.
Your design, colours, animations and pages are unchanged. Only the way the text and pictures are stored changed.

## How it works (in 4 lines)
1. You log in at `/admin/` and edit content (text, images, videos, articles, projects).
2. When you click **Publish**, Decap saves your change to your GitHub repository.
3. Cloudflare Pages notices the change and rebuilds the website automatically (about 1 minute).
4. The live website shows your update.

The pages are generated from the files in `content/` by `build.py` (a small script that comes with the project). You never need to run it yourself: Cloudflare does it.

---

# PART A: One-time setup (about 30 minutes)

## Step 1: Put this project in your GitHub repository
Your repository: `thebrandifi/portfolio` (branch `main`).

**Safest way (recommended): use a separate branch first**
1. Go to your repository on github.com. Click the branch button (it says `main`) and type `cms-setup` to create a new branch.
2. Copy everything from this project folder into the repository on that branch. Easiest with **GitHub Desktop** (free): clone the repository, copy the files in, commit, push. (The GitHub website upload only accepts 100 files at a time and files under 25 MB, so GitHub Desktop is easier.)
3. Do NOT upload the `dist/` folder (it is created automatically).
4. The old website pages (`index.html`, `about/`, `services/`, and so on) are no longer needed once this works, because the pages are now generated. Keep them until step 4 is tested, then delete them.

## Step 2: Cloudflare Pages settings
In Cloudflare: **Workers & Pages → your project → Settings → Builds & deployments** (or "Build configuration").
| Setting | Value |
|---|---|
| Production branch | `main` |
| Build command | `python3 build.py` |
| Build output directory | `dist` |
| Root directory | leave empty |
| Environment variable (Production **and** Preview) | `PYTHON_VERSION` = `3.12` |

Make sure the project uses the newest "Build system version" (Settings → Builds → Build system version → v3).
Then push your `cms-setup` branch: Cloudflare creates a **preview** link. Open it and check the website looks exactly like your current one. If it does, merge `cms-setup` into `main` on GitHub. Your live website now builds from the new system.

## Step 3: Decap Turbo (the login system)
Decap Turbo is the official sign-in service for Decap CMS with GitHub. You must do this yourself because it needs your accounts.
1. Go to **https://decapcms.org/turbo/** (documentation: https://decapcms.org/docs/turbo-getting-started/) and create an account (sign in with GitHub).
2. Install the **Decap Turbo GitHub App** when asked, and give it access to the repository `thebrandifi/portfolio` only.
3. Create a **site** in Turbo with these answers:
   - Repository: `thebrandifi/portfolio`
   - Branch: `main`
   - Config file path: `admin/config.yml`
   - Admin interface URL: `https://appau.thebrandifi.com` (the address only, no `/admin`)
4. Turbo shows a **Site ID**. Copy it.
5. Open `admin/config.yml` in your repository, find this line and paste your Site ID:
   ```
   turbo_site_id: REPLACE_WITH_YOUR_TURBO_SITE_ID
   ```
   Commit the change. (A Site ID is not a secret. No password or token is ever stored in the website.)
6. Check Turbo's pricing page for the plan you need. At the time of writing the docs describe a free plan with limits (such as one site), but check the current terms.

## Step 4: First login
1. Open **https://appau.thebrandifi.com/admin/**
2. Click the login button and sign in through Turbo/GitHub.
3. Only GitHub accounts that have write access to your repository can edit. Nobody else can.

---

# PART B: Everyday use

**Edit text:** Admin → choose a section (Homepage, About, Services, and so on) → change the text → **Publish** (top right). Wait about 1 minute, then refresh the website.

**What each section controls**
| Section | What it edits |
|---|---|
| Homepage | The top section, short About, expertise block, Think/Create/Influence, featured projects, statement, page title and description for Google |
| About | Biography, profile picture, "at a glance" facts, experience, education, certificates |
| Services | Areas of expertise and the 10 services (add, edit, reorder, delete) |
| Works (Projects) | Each video project: title, category, description, video, cover picture, order, draft |
| Insights (Articles) | Each article: title, text, date, image, category, related articles, draft |
| Contact & Settings | Emails, WhatsApp, phone, location, social links, banner text, FAQ, profile data for Google |
| Other pages | AI & Tools (tools and logos), Works page text, Insights page text, Privacy page |

**Upload or replace an image:** in any image field click **Choose an image → Upload**. It is saved in `assets/uploads/`. To replace one, choose a new image in the same field.
Tip: the profile picture should be a PNG or WebP with a transparent background.

**Add a project:** Works → **New Project** → fill in the fields, upload the video (MP4, vertical 9:16, ideally under 20 MB) and an optional cover picture → Publish. A new category automatically gets its own filter button.

**Write an article:** Insights → **New Article**. Fill in title, description, summary, category, date and the text. The first paragraph becomes the large introduction. Use "Heading 2" for sections. Tick **Draft** to save it without publishing, and untick it when it is ready.

**Delete something:** open the item and use **Delete**. For a service, tool or FAQ entry, use the delete button on that entry inside the list.

**Add your social media links:** Contact & Settings → Social media links. When at least two are filled in, the Facebook, X, Instagram, TikTok and LinkedIn logos appear in the footer and on the Contact page automatically, and the links are added to your Google profile data.

**Hide a tool or project temporarily:** switch off **Show on the website** (tools) or tick **Draft** (projects and articles).

---

# PART C: If something goes wrong
- **I published but the site did not change:** open Cloudflare Pages → Deployments. If the latest build says "Failed", open it: the message starts with `BUILD ERROR` and says which file or field is the problem. The previous version of the site stays live while a build fails.
- **I cannot log in:** check the Site ID in `admin/config.yml`, that the Turbo site's admin URL is exactly `https://appau.thebrandifi.com`, and that your GitHub account has write access to the repository.
- **An image looks broken:** check the file really exists in `assets/uploads/` in GitHub. The Cloudflare build log lists any file that a page refers to but cannot find (`WARNING: a page refers to a file...`).
- **Test everything on your own computer (optional):** install Python 3, run `python3 build.py`, then `python3 -m http.server -d dist` and open http://localhost:8000. Run `python3 tests/test_cms.py` to re-check that every dashboard field is connected to the website.

# What is in this project
- `admin/` The dashboard (`index.html`, `config.yml`)
- `content/` All editable content (one file per page, plus `works/` and `insights/` folders)
- `templates/` The page layouts (design). You normally never edit these.
- `assets/` Styles, scripts, logos, videos, portrait and your uploads
- `static/` Favicon, share image, 404 page, security and caching rules
- `build.py` Builds the website from content + templates
- `tests/test_cms.py` Checks that everything is connected
