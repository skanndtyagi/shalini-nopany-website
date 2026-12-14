# Interactive Media & Exhibition Features Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Enable users to click media items on the Recognition page to reveal article/interview content, and click exhibitions to view associated images in a gallery.

**Architecture:** Extend existing lightbox pattern (portfolio) to exhibitions, then add a separate modal system for media content. Media items open inline text modals; exhibitions open image lightboxes. Reuse existing `site.js` lightbox mechanics where possible. Two separate content reveal mechanisms, each self-contained.

**Tech Stack:** Python (build_site.py), HTML, CSS, vanilla JavaScript (site.js), WebP images

**Spec:** Reference old site behavior at sites.dharmah.in (media.html, exhibitions.html). Shalini's request: "pressing media shows article/interview", "clicking exhibitions shows pics".

## Global Constraints

- Static site generation (Python, no server)
- All image assets must be WebP (700px thumbs, 1800px full)
- Mobile-first responsive (860px breakpoint)
- Typography: Piazzolla serif + Archivo sans
- No new dependencies; use vanilla JS only

---

## File Structure

**Files to create:**
- None (reuse existing structure)

**Files to modify:**
- `content/recognition.json` — Add article URLs/content to media items
- `content/exhibitions.json` — Add image URLs to exhibition entries
- `scripts/build_site.py` — Update `build_recognition()` and `build_exhibitions()` to generate interactive HTML
- `assets/js/site.js` — Add media modal handler + support multiple lightbox instances
- `assets/css/style.css` — Add media modal styles (lightbox already exists)

---

## Task 1: Update content/recognition.json with media links

**Files:**
- Modify: `content/recognition.json`

**Interfaces:**
- Consumes: Current recognition.json structure (media array with title, source)
- Produces: Media items with new `link` or `content` field for display

**Goal:** Add URLs or article content that reveal when clicked.

- [ ] **Step 1: Read current recognition.json**

```bash
cat content/recognition.json | head -50
```

Expected: See current structure with media items (Creative Conscious Culture, Buzz TV, etc.)

- [ ] **Step 2: Identify media items needing URLs**

Media items from previous context:
- Creative Conscious Culture article
- Buzz TV
- Kolkata Heart Beats
- Manhattan Magazine

- [ ] **Step 3: Add `link` field to each media item**

Update structure from:
```json
{"title": "Creative Conscious Culture", "source": "Article"}
```

To:
```json
{"title": "Creative Conscious Culture", "source": "Article", "link": "https://example.com/article"}
```

OR if embedding short content:
```json
{"title": "Creative Conscious Culture", "source": "Article", "content": "Article text here..."}
```

**Decision:** Use `link` field (URL) for now. If URLs unavailable, provide placeholder values Shalini can update.

- [ ] **Step 4: Commit**

```bash
git add content/recognition.json
git commit -m "feat: add media links to recognition.json

Each media item now includes a 'link' field pointing to the
article or interview source."
```

---

## Task 2: Update content/exhibitions.json with image URLs

**Files:**
- Modify: `content/exhibitions.json`

**Interfaces:**
- Consumes: Current exhibitions.json (16 exhibitions with date, title, venue, description)
- Produces: Exhibitions with new `images` array (URLs to associated images)

**Goal:** Each exhibition can have multiple associated images that appear in a lightbox.

- [ ] **Step 1: Read current exhibitions.json**

```bash
cat content/exhibitions.json | python3 -m json.tool | head -80
```

Expected: See exhibition structure with title, venue, description, etc.

- [ ] **Step 2: Add `images` array to each exhibition**

Update structure from:
```json
{"date": "2021-03-15", "title": "Park Circus", "venue": "...", "description": "..."}
```

To:
```json
{"date": "2021-03-15", "title": "Park Circus", "venue": "...", "description": "...", "images": ["images/web/exhibitions/park-circus-1-full.webp", "images/web/exhibitions/park-circus-2-full.webp"]}
```

- [ ] **Step 3: Use existing image filenames**

Check `site/assets/images/` for existing exhibition images. Populate `images` array with WebP full-size paths for each exhibition. If images missing, use empty array `[]` for now.

- [ ] **Step 4: Commit**

```bash
git add content/exhibitions.json
git commit -m "feat: add image URLs to exhibitions.json

Each exhibition now includes an 'images' array with paths to
associated exhibition photos (WebP format, 1800px max width)."
```

---

## Task 3: Extend build_site.py to generate media modal triggers

**Files:**
- Modify: `scripts/build_site.py` (function `build_recognition()`)

**Interfaces:**
- Consumes: recognition.json with media items having `link` field
- Produces: HTML with `data-media-id` attributes on media items, hidden modal HTML

**Goal:** Generate clickable media items that trigger a modal with article content.

- [ ] **Step 1: Locate `build_recognition()` function**

```bash
grep -n "def build_recognition" scripts/build_site.py
```

Expected: Find function definition around line 400+

- [ ] **Step 2: Add media modal HTML template to `build_recognition()`**

After the main HTML generation, add hidden modal:

```python
# In build_recognition(), add before return statement:
media_modal_html = '''
<div id="media-modal" class="media-modal" hidden>
  <div class="media-modal-content">
    <button class="media-modal-close" type="button">×</button>
    <h2 id="media-modal-title"></h2>
    <div id="media-modal-body"></div>
    <a id="media-modal-link" href="#" target="_blank" class="media-modal-link">Read full article →</a>
  </div>
</div>
'''
content += media_modal_html
```

- [ ] **Step 3: Generate data attributes on media items**

In `build_recognition()`, find where media items are rendered (in `.rec-block li` elements). Add data attributes:

```python
# Replace existing media list item generation with:
for media in recognition_data['media']:
    media_id = media['title'].lower().replace(' ', '-')
    link = media.get('link', '#')
    source = media.get('source', '')
    content_html = f'''
    <li data-media-id="{media_id}" data-media-link="{link}" style="cursor: pointer;">
      <b>{media['title']}</b>
      <span class="src">{source}</span>
    </li>
    '''
```

- [ ] **Step 4: Commit**

```bash
git add scripts/build_site.py
git commit -m "feat: add media modal HTML and data attributes

Recognition page now includes a hidden media modal element
and media items are marked with data-media-id and data-media-link
attributes for JavaScript interaction."
```

---

## Task 4: Extend build_site.py to generate exhibition lightbox triggers

**Files:**
- Modify: `scripts/build_site.py` (function `build_exhibitions()`)

**Interfaces:**
- Consumes: exhibitions.json with `images` array field
- Produces: HTML with `data-lightbox-index` and data attributes on exhibition items

**Goal:** Generate clickable exhibition items that open a lightbox gallery of associated images.

- [ ] **Step 1: Locate `build_exhibitions()` function**

```bash
grep -n "def build_exhibitions" scripts/build_site.py
```

- [ ] **Step 2: Modify exhibition list rendering to add lightbox triggers**

Current exhibitions list shows `.exh-row` divs with date/title/venue. Wrap each title in a clickable button:

```python
# In build_exhibitions(), find the .exh-row generation:
for idx, exh in enumerate(exhibitions_data):
    images = exh.get('images', [])
    exh_id = exh['title'].lower().replace(' ', '-')
    
    # Make title clickable only if images exist
    if images:
        title_html = f'<button data-lightbox-index="{idx}" class="exh-title-btn">{exh["title"]}</button>'
    else:
        title_html = f'<h3 class="exh-title">{exh["title"]}</h3>'
    
    # Build full HTML row with title_html instead of plain title
```

- [ ] **Step 3: Add hidden lightbox container for exhibitions**

Add at end of `build_exhibitions()`:

```python
# Build hidden lightbox for exhibition images
lightbox_triggers = []
for idx, exh in enumerate(exhibitions_data):
    images = exh.get('images', [])
    if images:
        for img_path in images:
            thumb_path = img_path.replace('-full.webp', '-thumb.webp')
            lightbox_triggers.append(f'''
            <button data-lightbox-index="{idx}" data-thumb="{thumb_path}" 
                    data-full="{img_path}" data-caption="{exh['title']}" style="display:none;"></button>
            ''')

# Add to HTML
content += '<div id="exhibitions-lightbox-triggers">' + ''.join(lightbox_triggers) + '</div>'
```

- [ ] **Step 4: Commit**

```bash
git add scripts/build_site.py
git commit -m "feat: add exhibition lightbox triggers

Exhibition titles are now clickable buttons. Hidden data elements
store image URLs. JavaScript will populate the lightbox when
an exhibition is clicked."
```

---

## Task 5: Add media modal CSS styles

**Files:**
- Modify: `assets/css/style.css`

**Interfaces:**
- Consumes: Existing CSS variables (colors, z-index layers)
- Produces: `.media-modal`, `.media-modal-content`, `.media-modal-close` styles

**Goal:** Style the media modal to match existing design (reuse lightbox styling patterns).

- [ ] **Step 1: Add media modal styles before closing `style.css`**

```css
/* media modal */
.media-modal {
  position: fixed; inset: 0; background: rgba(13, 11, 9, 0.95); z-index: 100;
  display: none; flex-direction: column; align-items: center; justify-content: center;
  padding: 2em;
}
.media-modal[open], .media-modal:not([hidden]) {
  display: flex;
}
.media-modal-content {
  background: var(--paper); color: var(--ink); max-width: 70ch;
  padding: 2.4em; border-radius: 4px; max-height: 80vh; overflow-y: auto;
  position: relative; box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}
.media-modal-close {
  position: absolute; top: 1.2em; right: 1.2em; background: none; border: none;
  color: var(--dim); font-size: 1.8rem; cursor: pointer; z-index: 10;
}
.media-modal-close:hover { color: var(--ink); }
.media-modal-title { font-family: var(--serif); font-size: 1.4rem; margin: 0 0 1em; }
.media-modal-body { font-family: var(--serif); font-size: 1rem; line-height: 1.7; margin-bottom: 1.5em; }
.media-modal-link {
  display: inline-block; color: var(--accent); border-bottom: 2px solid var(--accent);
  font-family: var(--sans); font-size: 0.9rem; font-weight: 600; padding-bottom: 0.2em;
  transition: opacity 0.2s;
}
.media-modal-link:hover { opacity: 0.7; }

@media (max-width: 860px) {
  .media-modal-content { padding: 1.6em; max-width: 90vw; }
  .media-modal { padding: 1em; }
}
```

- [ ] **Step 2: Commit**

```bash
git add assets/css/style.css
git commit -m "style: add media modal CSS

Modal styling matches existing design system (colors, typography,
responsive behavior). Reuses Piazzolla/Archivo and sidebar color palette."
```

---

## Task 6: Add JavaScript handlers for media modal

**Files:**
- Modify: `assets/js/site.js`

**Interfaces:**
- Consumes: HTML elements with `data-media-id`, `data-media-link` attributes
- Produces: Media modal open/close behavior, click handlers

**Goal:** Wire media items to open modal with article info.

- [ ] **Step 1: Add media modal handler to site.js**

Append to `site.js`:

```javascript
(function(){
  var modal = document.getElementById('media-modal');
  if (!modal) return;
  
  var closeBtn = modal.querySelector('.media-modal-close');
  var title = modal.querySelector('#media-modal-title');
  var body = modal.querySelector('#media-modal-body');
  var link = modal.querySelector('#media-modal-link');
  var triggers = Array.prototype.slice.call(document.querySelectorAll('[data-media-id]'));
  
  function open(trigger) {
    title.textContent = trigger.querySelector('b').textContent;
    link.href = trigger.getAttribute('data-media-link');
    body.textContent = 'Article content loading...'; // Placeholder
    modal.hidden = false;
    document.body.style.overflow = 'hidden';
  }
  
  function close() {
    modal.hidden = true;
    document.body.style.overflow = '';
  }
  
  triggers.forEach(function(t) {
    t.addEventListener('click', function() { open(t); });
  });
  
  closeBtn && closeBtn.addEventListener('click', close);
  
  modal.addEventListener('click', function(e) {
    if (e.target === modal) close();
  });
  
  document.addEventListener('keydown', function(e) {
    if (modal.hidden) return;
    if (e.key === 'Escape') close();
  });
})();
```

- [ ] **Step 2: Commit**

```bash
git add assets/js/site.js
git commit -m "feat: add media modal JavaScript handlers

Media items now trigger modal open/close. Keyboard support (Escape)
and click-outside-to-close. Placeholder content displays."
```

---

## Task 7: Extend JavaScript to support exhibition lightbox

**Files:**
- Modify: `assets/js/site.js`

**Interfaces:**
- Consumes: Exhibition lightbox triggers with `data-lightbox-index`, `data-thumb`, `data-full`, `data-caption`
- Produces: Separate lightbox instance for exhibitions

**Goal:** Create a second lightbox instance for exhibition images (reuse existing pattern).

- [ ] **Step 1: Add exhibition gallery opener to site.js**

Append:

```javascript
(function(){
  var exhibitionTitles = Array.prototype.slice.call(
    document.querySelectorAll('.exh-title-btn')
  );
  
  exhibitionTitles.forEach(function(btn, idx) {
    btn.addEventListener('click', function(e) {
      e.preventDefault();
      var triggers = Array.prototype.slice.call(
        document.querySelectorAll('[data-lightbox-index="' + idx + '"][data-full]')
      );
      if (triggers.length) {
        // Reuse portfolio lightbox by triggering first image
        triggers[0].click();
      }
    });
  });
})();
```

- [ ] **Step 2: Commit**

```bash
git add assets/js/site.js
git commit -m "feat: wire exhibition titles to image gallery

Clicking an exhibition title now opens a lightbox showing
associated exhibition images. Reuses existing lightbox component."
```

---

## Task 8: Test media and exhibition interactivity locally

**Files:**
- No changes (testing only)

**Goal:** Verify clickable media items and exhibitions work end-to-end.

- [ ] **Step 1: Rebuild site**

```bash
python3 scripts/build_site.py
```

Expected: No errors, HTML generated in `site/`

- [ ] **Step 2: Start local server**

```bash
cd site
python3 -m http.server 8000
```

Navigate to http://localhost:8000

- [ ] **Step 3: Test media modal on Recognition page**

1. Open http://localhost:8000/recognition.html
2. Scroll to "Media" section
3. Click on a media item (e.g., "Creative Conscious Culture")
4. Verify modal opens showing title
5. Click X or press Escape to close
6. Click "Read full article →" link (should open in new tab)

**Expected:** Modal appears, closes cleanly, link works.

- [ ] **Step 4: Test exhibition lightbox**

1. Open http://localhost:8000/exhibitions.html
2. Click on an exhibition title (e.g., "Park Circus")
3. Verify lightbox opens with associated images (if images exist)
4. Use arrow keys and filmstrip to navigate
5. Press Escape to close

**Expected:** Lightbox appears, images display, navigation works.

- [ ] **Step 5: Test mobile (375px viewport)**

In browser DevTools, emulate mobile. Repeat steps 3–4 above on small screen.

**Expected:** Modal/lightbox responsive, close button accessible.

- [ ] **Step 6: Commit test results**

No code changes; just verify in transcript that manual QA passed.

```bash
git log --oneline | head -10  # Verify recent commits
```

---

## Task 9: Deploy and final verification

**Files:**
- No changes (deployment only)

**Goal:** Push to Vercel, verify live features work.

- [ ] **Step 1: Commit any remaining changes**

```bash
git status
# Should be clean
```

- [ ] **Step 2: Push to main**

```bash
git push origin master  # or main, depending on branch
```

- [ ] **Step 3: Vercel auto-deploys**

Check https://vercel.com dashboard. Deployment should complete in ~1–2 minutes.

- [ ] **Step 4: Test live on https://shalini-nopany.vercel.app**

1. Open Recognition page
2. Click media item → modal opens
3. Open Exhibitions page
4. Click exhibition → lightbox opens with images

**Expected:** All features work as in local testing.

- [ ] **Step 5: Get feedback from Shalini**

Share link, confirm media and exhibition interactivity meet expectations.

---
