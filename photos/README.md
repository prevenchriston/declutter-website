# Photos

Drop photos here using these exact file names (any of .jpg / .jpeg / .png / .webp / .heic),
then run `python3 build.py`. Images are resized and converted to WebP automatically.

| File name                 | Where it appears                                   |
|---------------------------|----------------------------------------------------|
| service-garage            | Garage Cleanouts card + page                       |
| service-junk              | Junk & Furniture Removal card + page               |
| service-hot-tub           | Hot Tub Removal card + page, home photo strip      |
| house-cleanout            | House & Estate Cleanouts card + page                |
| house-bagging             | House & Estate Cleanouts page                       |
| demolition-loader         | Demolition card + page                             |
| demolition-load           | Home photo strip                                   |
| lights-warm-white, lights-red-white, lights-full-roof, lights-dusk, lights-close-up | Christmas Lights page + home section (set `SHOW_CHRISTMAS = False` in build.py after the season) |
| crew-member               | Home "Local crew" section, About page, video poster |
| crew-team                | About page main photo                              |
| crew-group                | About page, above "Why trust the Declutter Team?"  |
| crew-vests                | Home "Local crew", photo strip                     |
| crew-trailer-driveway     | Home photo strip                                   |
| trailer-loaded            | Dumpster Rentals card + page, About page           |
| trailer-dumping           | Dumpster Rentals page, home "Donation & disposal", photo strip |
| crew-hauling-wood         | Home photo strip                                   |
| crew-mini-loader          | Home photo strip                                   |
| garage-after-wide         | Home photo strip                                   |

## Before / after sliders
Put pairs in `before-after/` named `<job>-before.jpg` and `<job>-after.jpg`
(e.g. `garage-derby-before.jpg` + `garage-derby-after.jpg`). Every pair shows up
automatically on the home page and every service-area page. Shoot both photos from
the same spot and angle — that's what makes the slider look great. Add a caption for
new pairs in `BA_CAPTIONS` inside `build.py`.

## Video
`video/garage-timelapse.mp4` plays in the home hero. `video/pavilion-job.mp4` (poster: `pavilion-poster`) is in the home "Local crew" section. `video/crew-intro.mp4` is on the About page.
Originals are kept in `_originals/` (not published).
