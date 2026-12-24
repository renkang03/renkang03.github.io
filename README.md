# My website

## See it on your computer

Double-click `preview.bat`. Your browser opens the site at http://localhost:8000. Edit any file, then refresh the page to see the change. Close the black window to stop.

It needs Python, which is already on this computer, and nothing else.

## Write a blog post

Add a file to the `posts` folder, named with the date and a short name:

    posts/2027-01-15-what-i-learned.md

Write it like this:

    ---
    title: What I learned this week
    summary: One sentence shown in the blog list.
    ---

    Your first paragraph. Use **bold**, *italic* and [links](https://example.com).

    ## A heading

    - A list item
    - Another one

    ![Describe the picture](images/photo.png)

That's all. The page, the blog list and the RSS feed update themselves, and your newest post becomes the cover story on the home page.

To give a post a main picture, add these lines under the title. The last two are optional.

    image: images/photo.png
    image_alt: Describe the picture for people who can't see it.
    caption: A line shown under the picture.
    image_position: right

`image_position` says which side to keep when the picture is cropped on a phone.

- Put pictures in `posts/images`.
- Add `draft: true` under the title to keep a post off the live site. You still see it in your preview.
- For code, put three backticks on the line before and after it.

## Change other things

| To change | Edit |
| --- | --- |
| The words on a page | the matching file in `pages` |
| Projects | `pages/projects.html` (copy a whole section to add one) |
| Your email or the site address | the `SITE` lines at the top of `build.py` |
| Resume | replace `static/ren-kang-lee-resume.pdf` (this copy leaves out your phone number) |
| Photo | replace `static/images/ren-kang-lee.webp`. For a PNG or JPG, also change the file name in `pages/index.html` and `pages/about.html` |
| Colors and fonts | the top of `static/style.css` |

The game in `static/play/endless-runner` is a copy. If you update the game on GitHub, copy the new files here too.

## Publish your changes

The site is at https://renkang03.github.io, and its files are in the public repository https://github.com/renkang03/renkang03.github.io. Every push to `main` rebuilds the site by itself, usually within a couple of minutes.

From a terminal in this folder:

    git add .
    git commit -m "Describe what changed"
    git push

Or without a terminal: open the `posts` folder on GitHub, choose **Add file > Upload files**, and commit. If you do that, run `git pull` here before you next edit on this computer.

If a change doesn't appear, look at the **Actions** tab on GitHub for an error.

Everything in the repository is public, including drafts. Only this `website` folder is online. Never add the folder above it, because that has your cover letters and the resume with your phone number.
