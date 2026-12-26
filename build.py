#!/usr/bin/env python3
"""
Declutter Junk Removal — static site builder.

    python3 build.py          # builds everything into ./site

Edit business info, services, areas, FAQs and reviews in the CONTENT section
below. Drop photos into ./photos (see photos/README.md) and rebuild; images are
resized and converted to WebP automatically (needs Pillow: pip3 install Pillow).
"""
import hashlib
import html
import json
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

try:
    from PIL import Image, ImageFilter, ImageOps, ImageDraw
    HAVE_PIL = True
except ImportError:  # still builds; photos are copied as-is
    HAVE_PIL = False

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'site'
PHOTOS = ROOT / 'photos'
STATIC = ROOT / 'static'
BRAND = ROOT / 'brand'
CACHE = ROOT / '.cache'

# ============================================================================
# CONTENT
# ============================================================================
SITE = {
    'name': 'Declutter Junk Removal',
    'short': 'Declutter',
    'url': 'https://www.thedeclutterteam.com',
    'phone': '(316) 749-8109',
    'tel': '+13167498109',
    'email': 'infodeclutterteam@gmail.com',
    'city': 'Wichita',
    'region': 'KS',
    'google': 'https://share.google/5ghHvq0JGjwLNMbYt',
    'instagram': 'https://instagram.com/thedeclutterteam',
    'facebook': 'https://facebook.com/thedeclutterteam',
    'tiktok': 'https://tiktok.com/@thedeclutterteam',
    'tagline': 'Cleaner spaces, brighter days.',
    # Quote requests become leads in the Declutter OS app (src/app/api/leads/website there)
    'form_endpoint': 'https://declutter-os.vercel.app/api/leads/website',
}

SERVICES = [
    {
        'slug': 'house-estate-cleanouts', 'key': 'house', 'name': 'House & Estate Cleanouts', 'icon': 'home',
        'photo': 'house-cleanout', 'photo_alt': 'The green Declutter dump trailer parked in front of a house for a cleanout',
        'photo2': 'house-bagging', 'photo2_alt': 'A Declutter crew member bagging up clothes during a house cleanout',
        'tagline': 'Whole homes, estates, garages, rentals and move-outs, cleared with care.',
        'meta': 'House and estate cleanouts in Wichita, KS. Whole homes, garages, rentals and move-outs cleared with care. Upfront pricing. Free quote: (316) 749-8109.',
        'intro': "Clearing out a home is a lot, especially when it belonged to someone you love. Whether it's a family estate, a rental a tenant left behind or a house you're getting ready to sell, we work at your pace, treat everything with respect and leave the place swept.",
        'included': [
            'Whole homes, or just the rooms you choose',
            'Garages, sheds and yards too',
            'Sorting with you, so nothing important gets tossed',
            'Usable items donated when possible',
            'All the lifting, loading and hauling',
            'A final sweep and walkthrough with you',
        ],
        'good_for': ['Families handling an estate', 'Getting ready to sell', 'Moving or downsizing', 'Landlords & property managers', 'Real estate agents'],
    },
    {
        'slug': 'junk-removal', 'key': 'junk', 'name': 'Junk Removal', 'icon': 'sofa',
        'photo': 'service-junk', 'photo_alt': 'Two Declutter crew members carrying an old couch down a wooden ramp',
        'ba': 'two-car-garage',
        'tagline': "Furniture, mattresses, appliances, hot tubs and more. Point to it and it's gone.",
        'meta': 'Junk and furniture removal in Wichita, KS. Couches, mattresses, appliances, electronics and household clutter hauled away. Upfront pricing: (316) 749-8109.',
        'intro': "One old couch or a whole houseful. Point to what you want gone and our crew does the lifting, loading and hauling — you don't have to touch a thing. Items in good shape get donated when possible; the rest is disposed of properly.",
        'included': [
            'Couches, recliners, tables, dressers and bed frames',
            'Mattresses and box springs',
            'Appliances and electronics',
            'Yard waste and general household clutter',
            'Hot tubs, cut down and hauled off',
            'Single items or full truckloads',
        ],
        'good_for': ['New furniture on the way', 'Downsizing', 'Spring cleaning', 'Helping a parent move', 'Clearing a spare room'],
    },
    {
        'slug': 'dumpster-rentals', 'key': 'dumpster', 'name': 'Dumpster Rentals', 'icon': 'truck',
        'photo': 'trailer-loaded', 'photo_alt': 'The green Declutter dump trailer loaded with old furniture',
        'photo2': 'trailer-dumping', 'photo2_alt': 'The Declutter dump trailer tipped up, emptying a load',
        'tagline': 'We drop it off. You fill it up. We haul it away.',
        'meta': 'Dumpster and dump trailer rentals in Wichita, KS. We deliver it, you load it, and we haul it away and dump it. Free quote: (316) 749-8109.',
        'intro': "Rather load it yourself? We'll bring our dump trailer to your place. Fill it on your own schedule, then call us and we'll haul it away and dump it for you.",
        'included': [
            'Drop-off at your place',
            'Load it yourself, at your own pace',
            'Pick-up when you are done',
            'Hauling and dumping handled by us',
            'A clear price before we deliver',
        ],
        'good_for': ['Remodels', 'Big cleanouts', 'Moving', 'Yard projects', 'DIY weekends'],
        'steps_title': 'Four steps. You set the pace.',
        'steps': [
            ('Tell us about the project', 'What you are tossing, and where.'),
            ('Get your price', 'Clear and upfront, before we deliver.'),
            ('Fill it up', 'We drop it off and you load it.'),
            ('We haul it away', 'Call us and it is gone.'),
        ],
        'faqs': [
            ('How much does a dumpster rental cost?',
             'It depends on what you are tossing, how much there is, and how long you need it. Tell us about the project and we will give you a clear price before we deliver.'),
            ('What can I put in it?',
             'Most non-hazardous junk: furniture, household clutter, yard waste and more. Ask us first about anything heavy or unusual, like concrete, dirt, tires, paint or chemicals.'),
            ('Can you load it for me?',
             'Yes. If you would rather not lift a thing, our crew can do the whole job. Just ask for <a href="/services/junk-removal/">junk removal</a> instead.'),
        ],
    },
    {
        'slug': 'demolition', 'key': 'demolition', 'name': 'Demolition', 'icon': 'hammer',
        'photo': 'demolition-loader', 'photo_alt': 'A Declutter crew member using a tracked loader to carry torn-out deck wood',
        'video': 'pavilion-job', 'video_poster': 'pavilion-poster',
        'tagline': 'Decks, sheds and pavilions torn down, hauled off and cleaned up.',
        'meta': 'Deck, shed and pavilion demolition in Wichita, KS. We tear it down, haul it away and clean up after. Free quote: (316) 749-8109.',
        'intro': "Got a rotting deck, an old shed or a pavilion you're done with? One crew tears it down, loads it up and hauls it away, so you don't have to hire one company to knock it down and another to take it.",
        'included': [
            'Tear-down of decks, sheds, pavilions and similar outdoor structures',
            'Equipment for the heavy lifting',
            'Loading and hauling away the debris',
            'Clean-up of the area when we finish',
            'A clear price before we start',
        ],
        'good_for': ['Rotting decks', 'Old sheds', 'Pavilions & pergolas', 'Playsets', 'Making room to build'],
        'steps': [
            ('Send photos', 'Show us the structure from a few sides.'),
            ('Get your price', 'Clear and upfront, before work begins.'),
            ('We tear it down', 'Taken apart, loaded and hauled off.'),
            ('Start fresh', 'We clean up before we leave.'),
        ],
        'steps_title': 'Four steps. One crew.',
        'faqs': [
            ('How much does demolition cost?',
             'It depends on the size of the structure, what it is made of and how easy it is to reach. Send us a few photos and we will give you a clear price before any work begins.'),
            ('What can you tear down?',
             'Decks, sheds, pavilions, pergolas, playsets and similar outdoor structures. Have something else in mind? Send a photo and we will tell you if it is a job for us.'),
            ('Do you haul everything away?',
             'Yes. Loading, hauling and disposal are part of the job.'),
            ('Is there anything I should do first?',
             'Tell us about any power, gas or water lines running to the structure, and check whether your city or HOA needs a permit. We are happy to talk it through.'),
        ],
    },
    {
        'slug': 'christmas-lights', 'key': 'christmas', 'seasonal': True, 'name': 'Christmas Lights', 'icon': 'bulb',
        'photo': 'lights-warm-white', 'photo_alt': 'A Wichita-area home with warm white Christmas lights along every roofline at night',
        'hero': 'lights-peak', 'hero_alt': 'Red and white Christmas lights on the peaks of a Wichita-area home at night', 'logo': True,
        'photo2': 'lights-close-up', 'photo2_alt': 'Close-up of red and white bulbs along a roof ridge at sunset',
        'tagline': 'You pick the look. We do the ladders.',
        'title': 'Christmas Light Installation in Wichita, KS | Declutter',
        'meta': 'Christmas light installation in Wichita, KS. Clean rooflines in warm white or red and white, hung by our crew. Free quote: (316) 749-8109.',
        'intro': "Come home to a house that glows, without climbing a single ladder. Our crew hangs clean, even lines along your roof and peaks, so your place looks its best all season.",
        'included': [
            'Lights along your rooflines, ridges and peaks',
            'Warm white, or classic red and white',
            'Straight, evenly spaced lines',
            'All the ladder and roof work done by our crew',
            'A clear price before we start',
        ],
        'good_for': ['Homes', 'Two-story rooflines', 'Busy families', 'Skipping the ladder', 'Surprising the kids'],
        'steps_title': 'Four steps to a brighter house.',
        'steps': [
            ('Send a photo', 'One picture of the front of your house.'),
            ('Get your price', 'Clear and upfront, before work begins.'),
            ('We hang the lights', 'You stay on the ground.'),
            ('Enjoy the season', 'Plug in and admire it.'),
        ],
        'faqs': [
            ('How much do Christmas lights cost?',
             'It depends on the size and shape of your roof and how much of it you want lit. Send us a photo of your house and we will give you a clear price before we start.'),
            ('What colors can I get?',
             'Warm white and red and white are our most popular looks. Have something else in mind? Ask us.'),
            ('Do you take them down too?',
             'We can. Ask about take-down when you get your quote.'),
            ('How soon can you come out?',
             'December fills up fast. Call or text <a href="tel:+13167498109">(316) 749-8109</a> and we will tell you the next open spot.'),
        ],
        'gallery': [
            ('lights-red-white', 'Home with red and white Christmas lights on its peaks and gutters'),
            ('lights-full-roof', 'Ranch home with warm white lights outlining the whole roof'),
            ('lights-dusk', 'Brick home with red and white lights along every ridge at dusk'),
        ],
        'cta': ('Less ladder.', 'More sparkle.', 'Send us a photo of your house and we will send you a price. Free, with no obligation.'),
    },
    # Pages with a 'parent' stay online for Google but aren't listed as main services
    {
        'slug': 'garage-cleanouts', 'key': 'garage', 'parent': 'house', 'name': 'Garage Cleanouts', 'icon': 'warehouse',
        'photo': 'service-garage', 'photo_alt': 'A single-car garage in Wichita after a Declutter cleanout, floor cleared and swept',
        'ba': 'garage-packed',
        'tagline': 'Turn that packed garage back into usable space.',
        'meta': 'Garage cleanouts in Wichita, KS. We haul the junk, organize what stays and sweep up — usually in one visit. Upfront pricing. Free quote: (316) 749-8109.',
        'intro': "Boxes that haven't been opened since the last move, a treadmill nobody uses, broken tools and old furniture — it adds up until the car lives in the driveway. We clear out everything you don't want, help organize what stays, and sweep the floor before we leave.",
        'included': [
            'Hauling away anything non-hazardous you want gone',
            'Sorting with you — you decide what stays and what goes',
            'Organizing what stays so you can find it again',
            'All lifting, loading and hauling done by our crew',
            'A full sweep-out before we leave',
        ],
        'good_for': ['Parking in your garage again', 'Getting a home ready to sell', 'After a move', 'Clearing a workshop', 'A seasonal reset'],
    },
    {
        'slug': 'hot-tub-removal', 'key': 'hot-tub', 'parent': 'junk', 'name': 'Hot Tub Removal', 'icon': 'waves',
        'photo': 'service-hot-tub', 'photo_alt': 'Declutter crew member cutting down an old hot tub under a backyard pergola',
        'ba': 'hot-tub-removal',
        'tagline': 'We cut it down, haul it off and leave the patio clean.',
        'meta': 'Hot tub removal in Wichita, KS. We dismantle old hot tubs on-site, haul every piece away and clean up the patio. Free quote: (316) 749-8109.',
        'intro': "Old hot tubs are heavy, awkward and usually boxed in by fences, decks and pergolas. Our crew takes them apart right where they sit, carries every piece out, and cleans up behind us — so you get your patio back without renting a trailer or calling in favors.",
        'included': [
            'Cutting down and dismantling the tub on-site',
            'Removing the cabinet, cover and steps',
            'Hauling away every piece',
            'Working carefully around fences, decks and pergolas',
            'Clean-up of the pad or patio when we finish',
        ],
        'good_for': ["A tub that doesn't work anymore", 'Making room for a new one', 'Patio or backyard redos', 'Getting a home ready to sell'],
    },
]
# Christmas lights: homepage section, page, menus, quote form. Set to True next season and
# rebuild, and take the /services/christmas-lights/ redirect out of vercel.json.
SHOW_CHRISTMAS = False
if not SHOW_CHRISTMAS:
    SERVICES = [x for x in SERVICES if not x.get('seasonal')]

MAIN_SERVICES = [x for x in SERVICES if not x.get('parent') and not x.get('seasonal')]
LISTED_SERVICES = [x for x in SERVICES if not x.get('parent')]  # footer, quote form, area pages


AREAS = [
    {'slug': 'wichita', 'name': 'Wichita', 'pos': (300, 250), 'anchor': 'start', 'dx': 18, 'dy': 34,
     'intro': "Wichita is home base. From College Hill and Riverside to Delano, Midtown and the newer neighborhoods on the east and west sides, we clear garages, rentals, yards and whole homes across the city — usually with same-week scheduling."},
    {'slug': 'derby', 'name': 'Derby', 'pos': (382, 358), 'anchor': 'start', 'dx': 16, 'dy': 7,
     'intro': "Just south of Wichita, Derby is an easy trip for our crew. Whether it's a garage that has filled up over the years or a move-out on a tight timeline, we'll give you a clear upfront price and do all the heavy lifting."},
    {'slug': 'andover', 'name': 'Andover', 'pos': (458, 240), 'anchor': 'start', 'dx': 16, 'dy': 7,
     'intro': "Out east in Butler County, Andover homeowners call us for garage cleanouts, demolition, hot tub removal and furniture haul-away. Send a few photos and we'll get you a clear, upfront quote."},
    {'slug': 'maize', 'name': 'Maize', 'pos': (214, 160), 'anchor': 'end', 'dx': -16, 'dy': 7,
     'intro': "On Wichita's northwest side, Maize families call us when the garage, shed or storage room has gotten out of hand. We show up on time, do the lifting, and sweep up after."},
    {'slug': 'park-city', 'name': 'Park City', 'pos': (318, 138), 'anchor': 'start', 'dx': 16, 'dy': 7,
     'intro': "Just north of Wichita along I-135, Park City is right in our regular service area — for single items, full garages and rental property cleanouts."},
    {'slug': 'bel-aire', 'name': 'Bel Aire', 'pos': (388, 182), 'anchor': 'start', 'dx': 16, 'dy': 7,
     'intro': "In Bel Aire, northeast of Wichita, we help homeowners reclaim garages and backyards and help landlords turn properties over fast."},
    {'slug': 'haysville', 'name': 'Haysville', 'pos': (282, 352), 'anchor': 'end', 'dx': -16, 'dy': 7,
     'intro': "South of Wichita, Haysville homeowners use Declutter for everything from one old couch to a full-house cleanout — with upfront pricing and no hidden fees."},
    {'slug': 'goddard', 'name': 'Goddard', 'pos': (132, 250), 'anchor': 'middle', 'dx': 0, 'dy': 36,
     'intro': "West of Wichita along US-54, Goddard is part of our regular service area. We handle garage cleanouts, move-outs, hot tubs and furniture and appliance haul-away."},
]

FAQS = [
    ('How much does junk removal cost?',
     'Every job is priced by volume and item type. We give you a clear, upfront quote before any work begins — no hidden fees, no surprises.'),
    ('Do you offer same-day service?',
     'In many cases, yes. Call <a href="tel:+13167498109">(316) 749-8109</a> and we\'ll do our best to fit you in same-day or next-day. Otherwise, we\'ll schedule the earliest time that works for you.'),
    ('What items do you take?',
     'Almost anything non-hazardous: furniture, mattresses, appliances, electronics, hot tubs, yard waste, and general household clutter. Not sure about something? Just ask.'),
    ('Do I need to move anything beforehand?',
     'Nope. Point to what you want gone and our crew does all the lifting, loading, and hauling — you don\'t have to touch a thing.'),
    ('Can you clean out an entire property?',
     'Yes. We handle full cleanouts for homes, garages, and rental properties — ideal for landlords, property managers, and real estate professionals.'),
    ('What happens to my stuff?',
     'Items in good shape are donated when possible. Everything else is hauled to proper disposal facilities — not dumped somewhere it doesn\'t belong.'),
    ('How do I get a quote?',
     'Call or text <a href="tel:+13167498109">(316) 749-8109</a>, or <a href="/contact/">send us a few photos</a> through our quote form. We\'ll get back to you with a clear, upfront price — free, with no obligation.'),
]

# Paste REAL Google reviews here to switch on the reviews carousel, e.g.
# {'quote': '...', 'name': 'First L.', 'where': 'Riverside, Wichita'},
REVIEWS = []

ITEMS = ['Furniture', 'Mattresses', 'Appliances', 'Electronics', 'Hot tubs', 'Exercise equipment', 'Yard waste', 'Garage clutter', 'Household junk']

NAV = [
    ('services', 'Services', '/services/'),
    ('areas', 'Service Areas', '/areas/'),
    ('process', 'How It Works', '/#how-it-works'),
    ('about', 'Our Story', '/about/'),
    ('faq', 'FAQ', '/#faq'),
]

# ============================================================================
# ICONS (Lucide-style, 24px grid)
# ============================================================================
ICONS = {
    'phone': '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    'arrow': '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    'arrow-left': '<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>',
    'check': '<path d="M20 6 9 17l-5-5"/>',
    'shield': '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/><path d="m9 12 2 2 4-4"/>',
    'clock': '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    'calendar': '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/><path d="m9 16 2 2 4-4"/>',
    'tag': '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r="1.2"/>',
    'sparkles': '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/>',
    'truck': '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
    'warehouse': '<path d="M22 8.35V20a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8.35A2 2 0 0 1 3.26 6.5l8-3.2a2 2 0 0 1 1.48 0l8 3.2A2 2 0 0 1 22 8.35Z"/><path d="M6 18h12"/><path d="M6 14h12"/><rect width="12" height="12" x="6" y="10"/>',
    'sofa': '<path d="M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3"/><path d="M2 11v5a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a2 2 0 0 0-4 0v2H6v-2a2 2 0 0 0-4 0Z"/><path d="M4 18v2"/><path d="M20 18v2"/><path d="M12 4v9"/>',
    'waves': '<path d="M2 6c.6.5 1.2 1 2.5 1C7 7 7 5 9.5 5c2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 12c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 18c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/>',
    'hammer': '<path d="m15 12-8.373 8.373a1 1 0 1 1-3-3L12 9"/><path d="m18 15 4-4"/><path d="m21.5 11.5-1.914-1.914A2 2 0 0 1 19 8.172V7l-2.26-2.26a6 6 0 0 0-4.202-1.756L9 2.96l.92.82A6.18 6.18 0 0 1 12 8.4V10l2 2h1.172a2 2 0 0 1 1.414.586L18.5 14.5"/>',
    'key': '<path d="m15.5 7.5 2.3 2.3a1 1 0 0 0 1.4 0l2.1-2.1a1 1 0 0 0 0-1.4L19 4"/><path d="m21 2-9.6 9.6"/><circle cx="7.5" cy="15.5" r="5.5"/>',
    'archive': '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
    'camera': '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/>',
    'pin': '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    'message': '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    'mail': '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    'star': '<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"/>',
    'plus': '<path d="M5 12h14"/><path d="M12 5v14"/>',
    'menu': '<path d="M4 7h16"/><path d="M4 12h16"/><path d="M4 17h10"/>',
    'x': '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    'heart': '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    'bulb': '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
    'home': '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    'zap': '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    'recycle': '<path d="M7 19H4.815a1.83 1.83 0 0 1-1.57-.881 1.785 1.785 0 0 1-.004-1.784L7.196 9.5"/><path d="M11 19h8.203a1.83 1.83 0 0 0 1.556-.89 1.784 1.784 0 0 0 0-1.775l-1.226-2.12"/><path d="m14 16-3 3 3 3"/><path d="M8.293 13.596 7.196 9.5 3.1 10.598"/><path d="m9.344 5.811 1.093-1.892A1.83 1.83 0 0 1 11.985 3a1.784 1.784 0 0 1 1.546.888l3.943 6.843"/><path d="m13.378 9.633 4.096 1.098 1.097-4.096"/>',
    'play': '<path d="M6 4.5v15a1 1 0 0 0 1.5.86l12.5-7.5a1 1 0 0 0 0-1.72L7.5 3.64A1 1 0 0 0 6 4.5z"/>',
    'pause': '<rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/>',
    'upload': '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5"/><path d="M12 3v12"/>',
    'users': '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    'building': '<rect width="16" height="20" x="4" y="2" rx="2"/><path d="M9 22v-4h6v4"/><path d="M8 6h.01"/><path d="M16 6h.01"/><path d="M12 6h.01"/><path d="M12 10h.01"/><path d="M12 14h.01"/><path d="M16 10h.01"/><path d="M16 14h.01"/><path d="M8 10h.01"/><path d="M8 14h.01"/>',
    'dots': '<circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/>',
    'arrows-h': '<path d="m9 7-5 5 5 5"/><path d="m15 7 5 5-5 5"/>',
    'instagram': '<rect width="20" height="20" x="2" y="2" rx="5"/><path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"/><path d="M17.5 6.5h.01"/>',
    'facebook': '<path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/>',
}
FILLED = {'play', 'pause', 'star'}
TIKTOK = '<path class="ic-fill" d="M16.6 5.82A4.28 4.28 0 0 1 15.54 3h-3.09v12.4a2.59 2.59 0 0 1-2.59 2.5c-1.42 0-2.6-1.16-2.6-2.6 0-1.72 1.66-3.01 3.37-2.48V9.66c-3.45-.46-6.47 2.22-6.47 5.64 0 3.33 2.76 5.7 5.69 5.7 3.14 0 5.69-2.55 5.69-5.7V9.01a7.35 7.35 0 0 0 4.3 1.38V7.3s-1.88.09-3.24-1.48z"/>'
LEAF_PATH = 'M4 21c0-9 6.5-17 18-18-.6 10.6-7.4 17.3-16.3 17.9M6 19c3.2-4.6 7-8.2 11.5-10.6'


def icon(name, cls=''):
    body = TIKTOK if name == 'tiktok' else ICONS[name]
    fill = ' ic-fill' if name in FILLED else ''
    extra = f' {cls}' if cls else ''
    return f'<svg class="ic{fill}{extra}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{body}</svg>'


def esc(s):
    return html.escape(s, quote=True)


# ============================================================================
# IMAGES
# ============================================================================
IMG_EXTS = ('.jpg', '.jpeg', '.png', '.webp', '.heic')
WIDTHS = (480, 800, 1200, 1800)
IMG_OUT = OUT / 'assets' / 'img'
_img_cache = {}


def find_photo(name):
    base = PHOTOS / name
    for ext in IMG_EXTS:
        for cand in (base.with_suffix(ext), base.with_suffix(ext.upper())):
            if cand.exists():
                return cand
    return None


def process(src):
    if src in _img_cache:
        return _img_cache[src]
    digest = hashlib.md5(src.read_bytes()).hexdigest()[:8]
    stem = re.sub(r'[^a-z0-9]+', '-', src.stem.lower()).strip('-')
    IMG_OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(exist_ok=True)

    if not HAVE_PIL:
        dest = IMG_OUT / f'{stem}-{digest}{src.suffix.lower()}'
        shutil.copy2(src, dest)
        info = {'webp': [], 'jpg': f'/assets/img/{dest.name}', 'w': None, 'h': None}
        _img_cache[src] = info
        return info

    path = src
    if src.suffix.lower() == '.heic':  # iPhone photos: convert with macOS sips
        path = CACHE / f'{stem}-{digest}.jpg'
        if not path.exists():
            subprocess.run(['sips', '-s', 'format', 'jpeg', str(src), '--out', str(path)], check=True, capture_output=True)

    im = None
    W = H = 0
    webp = []
    widths = [w for w in WIDTHS if w <= _peek_width(path)] or [_peek_width(path)]
    for w in widths:
        name = f'{stem}-{digest}-{w}.webp'
        cached = CACHE / name
        if not cached.exists():
            if im is None:
                im = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
            h = round(im.height * w / im.width)
            im.resize((w, h), Image.LANCZOS).save(cached, 'WEBP', quality=76, method=6)
        shutil.copy2(cached, IMG_OUT / name)
        webp.append((f'/assets/img/{name}', w))
    fw = min(1200, widths[-1])
    jname = f'{stem}-{digest}-{fw}.jpg'
    cached = CACHE / jname
    if not cached.exists():
        if im is None:
            im = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
        h = round(im.height * fw / im.width)
        im.resize((fw, h), Image.LANCZOS).save(cached, 'JPEG', quality=80, optimize=True, progressive=True)
    shutil.copy2(cached, IMG_OUT / jname)
    with Image.open(cached) as j:
        W, H = j.size
    info = {'webp': webp, 'jpg': f'/assets/img/{jname}', 'w': W, 'h': H}
    _img_cache[src] = info
    return info


def _peek_width(path):
    with Image.open(path) as im:
        w, h = im.size
        try:
            if im.getexif().get(274) in (5, 6, 7, 8):  # rotated 90°
                w = h
        except Exception:
            pass
    return w


def img(name, alt, sizes='100vw', eager=False, cls=''):
    src = find_photo(name)
    if not src:
        return placeholder(name)
    d = process(src)
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    dims = f' width="{d["w"]}" height="{d["h"]}"' if d['w'] else ''
    c = f' class="{cls}"' if cls else ''
    tag = f'<img src="{d["jpg"]}" alt="{esc(alt)}"{dims} {load} decoding="async"{c}>'
    if not d['webp']:
        return tag
    srcset = ', '.join(f'{u} {w}w' for u, w in d['webp'])
    return f'<picture><source type="image/webp" srcset="{srcset}" sizes="{sizes}">{tag}</picture>'


def img_url(name, width=800):
    src = find_photo(name)
    if not src:
        return ''
    d = process(src)
    for u, w in d['webp']:
        if w >= width:
            return u
    return d['webp'][-1][0] if d['webp'] else d['jpg']


def placeholder(name, extra=''):
    return (f'<div class="ph {extra}" role="img" aria-label="Photo coming soon">'
            f'<span>{icon("camera")} Add <code>photos/{esc(name)}.jpg</code></span></div>')


def ba_pairs():
    folder = PHOTOS / 'before-after'
    pairs = []
    if folder.exists():
        for f in sorted(folder.iterdir()):
            m = re.match(r'(.+)-before$', f.stem)
            if m and f.suffix.lower() in IMG_EXTS and find_photo(f'before-after/{m.group(1)}-after'):
                pairs.append(m.group(1))
    return pairs


BA_CAPTIONS = {
    'garage-packed': ('Packed garage cleanout', 'Room to park again'),
    'garage-boxes': ('Mattress & box haul-away', 'Floor space back'),
    'two-car-garage': ('Two-car garage cleanout', 'Wichita, KS · one visit'),
    'hot-tub-removal': ('Hot tub removal', 'Cut down, hauled off, patio rinsed'),
}


def ba(slug, eager=False, ratio='4 / 5'):
    title, sub = BA_CAPTIONS.get(slug, (slug.replace('-', ' ').title(), 'Wichita area'))
    before = img(f'before-after/{slug}-before', f'{title} — before', '(min-width: 760px) 50vw, 100vw', eager)
    after = img(f'before-after/{slug}-after', f'{title} — after', '(min-width: 760px) 50vw, 100vw', eager)
    return f'''<figure class="ba" data-reveal>
  <div class="ba-media" style="--ratio:{ratio}">
    <div class="ba-after">{after}</div>
    <div class="ba-before">{before}</div>
    <span class="tag ba-label ba-label--before">Before</span>
    <span class="tag tag--green ba-label ba-label--after">After</span>
    <input class="ba-range" type="range" min="0" max="100" value="50" aria-label="Compare before and after: {esc(title)}">
    <div class="ba-handle" aria-hidden="true"><span>{icon("arrows-h")}</span></div>
  </div>
  <figcaption><strong>{esc(title)}</strong><span>{esc(sub)}</span></figcaption>
</figure>'''


# ============================================================================
# SHARED PARTIALS
# ============================================================================
def header(active):
    links = []
    for key, label, href in NAV:
        cur = ' aria-current="page"' if key == active else ''
        links.append(f'<a href="{href}"{cur}>{label}</a>')
    mlinks = ''.join(
        f'<a href="{href}" style="--i:{i}">{label}{icon("arrow")}</a>'
        for i, (_, label, href) in enumerate(NAV + [('contact', 'Free Quote', '/contact/')]))
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="container header-inner">
    <a class="brand" href="/" aria-label="{SITE['short']} Junk Removal — home"><img src="/assets/brand/logo.png" alt="{SITE['short']} Junk Removal" width="{LOGO['w']}" height="{LOGO['h']}"></a>
    <nav class="nav" aria-label="Main">{''.join(links)}</nav>
    <div class="header-cta">
      <a class="header-phone" href="tel:{SITE['tel']}">{icon('phone')}{SITE['phone']}</a>
      <a class="btn btn-primary btn-sm header-quote" href="/contact/">Free Quote</a>
      <button class="menu-btn" type="button" aria-expanded="false" aria-controls="mobile-menu" aria-label="Open menu">{icon('menu', 'ic-menu')}{icon('x', 'ic-close')}</button>
    </div>
  </div>
</header>
<div class="mobile-menu" id="mobile-menu" inert>
  <nav aria-label="Mobile">{mlinks}</nav>
  <div class="mobile-menu-foot">
    <a class="btn btn-primary btn-block" href="tel:{SITE['tel']}">{icon('phone')}Call {SITE['phone']}</a>
    <a class="btn btn-ghost btn-block" href="sms:{SITE['tel']}">{icon('message')}Text us photos</a>
  </div>
</div>'''


def footer():
    svc = ''.join(f'<li><a href="/services/{s["slug"]}/">{s["name"]}</a></li>' for s in LISTED_SERVICES)
    areas = ''.join(f'<li><a href="/areas/{a["slug"]}/">{a["name"]}</a></li>' for a in AREAS)
    return f'''<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand">
        <img src="/assets/brand/logo.png" alt="{SITE['short']} Junk Removal" width="{LOGO['w']}" height="{LOGO['h']}" loading="lazy">
        <p>Locally owned junk removal and cleanouts in Wichita, KS. {SITE['tagline']}</p>
        <div class="socials">
          <a href="{SITE['instagram']}" aria-label="Instagram" rel="noopener">{icon('instagram')}</a>
          <a href="{SITE['facebook']}" aria-label="Facebook" rel="noopener">{icon('facebook')}</a>
          <a href="{SITE['tiktok']}" aria-label="TikTok" rel="noopener">{icon('tiktok')}</a>
        </div>
      </div>
      <div class="footer-col"><h2>Services</h2><ul>{svc}</ul></div>
      <div class="footer-col"><h2>Service areas</h2><ul>{areas}</ul></div>
      <div class="footer-col"><h2>Contact</h2><ul>
        <li><a href="tel:{SITE['tel']}">Call {SITE['phone']}</a></li>
        <li><a href="sms:{SITE['tel']}">Text {SITE['phone']}</a></li>
        <li><a href="mailto:{SITE['email']}">{SITE['email']}</a></li>
        <li><a href="/contact/">Get a free quote</a></li>
        <li><a href="/about/">Our story</a></li>
        <li><a href="/privacy/">Privacy policy</a></li>
      </ul></div>
    </div>
    <div class="footer-bottom">
      <span>© {date.today().year} {SITE['name']}. All rights reserved.</span>
      <span>Free estimates · Same-week scheduling · Licensed &amp; insured</span>
    </div>
  </div>
</footer>
<div class="action-bar" role="region" aria-label="Quick contact">
  <a class="btn btn-ghost" href="tel:{SITE['tel']}">{icon('phone')}Call</a>
  <a class="btn btn-ghost" href="sms:{SITE['tel']}">{icon('message')}Text</a>
  <a class="btn btn-primary" href="/contact/">Free quote</a>
</div>'''


def cta_band(title_a='Less junk.', title_b='More space.',
             sub='Get a free, no-obligation estimate. Most cleanouts are finished in a single day.', href='/contact/'):
    return f'''<section class="section cta" aria-labelledby="cta-title">
  <div class="container">
    <h2 class="sr-only" id="cta-title">{title_a} {title_b}</h2>
    <div class="fill-text" aria-hidden="true">
      <div class="outline">{title_a}<br>{title_b}</div>
      <div class="fill">{title_a}<br><span class="accent">{title_b}</span></div>
    </div>
    <p class="cta-sub" data-reveal>{sub}</p>
    <div class="cta-actions" data-reveal>
      <a class="btn btn-primary btn-magnetic" href="{href}">Get my free quote{icon('arrow', 'ic-arrow')}</a>
      <a class="btn btn-ghost" href="tel:{SITE['tel']}">{icon('phone')}Call {SITE['phone']}</a>
    </div>
    <p class="cta-note" data-reveal><span>{icon('check')}Free estimates</span><span>{icon('check')}Same-week scheduling</span><span>{icon('check')}Licensed &amp; insured</span></p>
  </div>
</section>'''


def faq_list(items, dark=False):
    out = []
    for q, a in items:
        out.append(f'''<details class="faq-item">
  <summary>{esc(q)}<span class="faq-icon">{icon('plus')}</span></summary>
  <div class="faq-a"><p>{a}</p></div>
</details>''')
    cls = ' dark-faq' if dark else ''
    return f'<div class="faq-list{cls}" data-reveal>{"".join(out)}</div>'


def svc_cards(level='h3'):
    cards = []
    for i, s in enumerate(MAIN_SERVICES):
        sizes = '(min-width: 700px) 50vw, 100vw'
        cards.append(f'''<article class="svc-card" data-reveal>
  <div class="svc-media">{img(s['photo'], s['photo_alt'], sizes)}</div>
  <div class="svc-body">
    <span class="svc-num">0{i + 1}</span>
    <{level} class="h3">{s['name']}</{level}>
    <p>{esc(s['tagline'])}</p>
    <span class="link-arrow">Learn more{icon('arrow')}</span>
  </div>
  <a class="cover" href="/services/{s['slug']}/" aria-label="{esc(s['name'])}"></a>
</article>''')
    return f'<div class="svc-grid">{"".join(cards)}</div>'


def christmas_section():
    if not SHOW_CHRISTMAS:
        return ''
    return f'''<section class="xmas" aria-labelledby="xmas-title">
  <div class="container">
    <div class="xmas-card" data-reveal>
      <div class="xmas-media">{img('lights-warm-white', 'A home outlined in warm white Christmas lights by the Declutter crew', '(min-width: 1240px) 1240px, 100vw')}</div>
      <div class="xmas-copy">
        <img class="xmas-logo" src="/assets/brand/christmas-logo.webp" alt="Declutter Christmas Lights" width="{XMAS_LOGO['w']}" height="{XMAS_LOGO['h']}" loading="lazy">
        <h2 class="h2" id="xmas-title">You pick the look. We do the ladders.</h2>
        <p>We hang Christmas lights too. Clean lines, every peak, and you never leave the ground.</p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="/services/christmas-lights/">See Christmas lights{icon('arrow', 'ic-arrow')}</a>
          <a class="btn btn-ghost" href="/contact/?service=christmas">Get a price</a>
        </div>
      </div>
    </div>
  </div>
</section>'''


def what_we_take():
    items = ''.join(f'<li>{icon("check")}{t}</li>' for t in ITEMS)
    return f'''<section class="take" aria-labelledby="take-title">
  <div class="container take-grid" data-reveal>
    <div>
      <h2 class="h3" id="take-title">What we take</h2>
      <p class="muted">Almost anything non-hazardous. Not sure? <a href="/contact/">Just ask</a>.</p>
    </div>
    <ul class="take-list">{items}</ul>
  </div>
</section>'''


def area_map(current=None):
    rings = ('<circle class="ring-fill" cx="300" cy="250" r="220"/>'
             '<circle class="ring" cx="300" cy="250" r="120"/><circle class="ring" cx="300" cy="250" r="220"/>')
    roads = ('<path class="road road--major" d="M322 20 L318 140 L305 250 L300 470"/>'  # I-135 / I-35
             '<path class="road road--major" d="M20 252 L300 250 L580 236"/>'          # US-54/400 (Kellogg)
             '<path class="road" d="M214 160 C 250 110, 360 110, 420 170 S 470 290, 400 350"/>'  # K-96
             '<path class="road" d="M300 250 L382 358 L420 460"/>'                      # K-15
             '<path class="road" d="M150 60 L214 160"/>')
    river = '<path class="river" d="M120 40 C 190 110, 250 170, 285 230 S 330 330, 318 470"/>'
    cities = []
    for a in AREAS:
        x, y = a['pos']
        hub = a['slug'] == 'wichita'
        cur = a['slug'] == current
        cls = 'map-city' + (' is-hub' if hub else '')
        cur_attr = ' aria-current="page"' if cur else ''
        core_style = ' style="fill:#fff"' if cur and not hub else ''
        r = 11 if hub else 7
        cities.append(
            f'<a class="{cls}" href="/areas/{a["slug"]}/" aria-label="Junk removal in {a["name"]}"'
            f'{cur_attr}>'
            f'<circle class="halo" cx="{x}" cy="{y}" r="{r + 8}"/>'
            f'<circle class="core" cx="{x}" cy="{y}" r="{r}"{core_style}/>'
            f'<text x="{x + a["dx"]}" y="{y + a["dy"]}" text-anchor="{a["anchor"]}">{a["name"]}</text></a>')
    return f'''<div class="map-card" data-reveal>
  <svg class="map" viewBox="0 0 600 480" role="img" aria-label="Map of the Wichita area towns Declutter serves">
    {rings}{roads}{river}{''.join(cities)}
  </svg>
  <span class="map-note">Wichita metro · not to scale</span>
</div>'''


# ============================================================================
# SCHEMA
# ============================================================================
def business_schema():
    return {
        '@context': 'https://schema.org',
        '@type': 'HomeAndConstructionBusiness',
        '@id': SITE['url'] + '/#business',
        'name': SITE['name'],
        'alternateName': 'The Declutter Team',
        'url': SITE['url'] + '/',
        'telephone': SITE['tel'],
        'email': SITE['email'],
        'logo': SITE['url'] + '/assets/brand/logo.png',
        'image': SITE['url'] + '/assets/brand/og.jpg',
        'description': 'Junk removal, garage cleanouts, hot tub removal and property cleanouts in Wichita, KS.',
        'address': {'@type': 'PostalAddress', 'addressLocality': 'Wichita', 'addressRegion': 'KS', 'addressCountry': 'US'},
        'areaServed': [{'@type': 'City', 'name': f'{a["name"]}, KS'} for a in AREAS],
        'sameAs': [SITE['instagram'], SITE['facebook'], SITE['tiktok']],
        'hasOfferCatalog': {
            '@type': 'OfferCatalog', 'name': 'Junk removal services',
            'itemListElement': [{'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': s['name'], 'url': f'{SITE["url"]}/services/{s["slug"]}/'}} for s in SERVICES],
        },
    }


def faq_schema(items):
    strip = lambda s: re.sub(r'<[^>]+>', '', s)
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': strip(a)}} for q, a in items]}


def crumbs_schema(trail):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE['url'] + u} for i, (n, u) in enumerate(trail)]}


def crumbs(trail):
    items = ''.join(
        f'<li><a href="{u}">{n}</a></li>' if i < len(trail) - 1 else f'<li aria-current="page">{n}</li>'
        for i, (n, u) in enumerate(trail))
    return f'<nav aria-label="Breadcrumb"><ol class="crumbs">{items}</ol></nav>'


# ============================================================================
# PAGE SHELL
# ============================================================================
PAGES = []  # for sitemap
ASSET_V = {}


def page(path, title, desc, main, active='', schema=(), noindex=False, preload=''):
    url = SITE['url'] + '/' + path
    canonical = url if not path.endswith('.html') else SITE['url'] + '/'
    ld = ''.join(f'<script type="application/ld+json">{json.dumps(s, separators=(",", ":"))}</script>' for s in schema)
    robots = '<meta name="robots" content="noindex">' if noindex else ''
    doc = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=AW-18363113421"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','AW-18363113421');</script>
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
{robots}
<meta name="theme-color" content="#0B0E0C">
<meta name="color-scheme" content="dark">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE['name']}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE['url']}/assets/brand/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/assets/brand/favicon-96.png" type="image/png" sizes="96x96">
<link rel="icon" href="/assets/brand/icon-192.png" type="image/png" sizes="192x192">
<link rel="manifest" href="/site.webmanifest">
<link rel="apple-touch-icon" href="/assets/brand/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,500..900&family=Instrument+Sans:wght@400..700&display=swap">
<link rel="stylesheet" href="/assets/css/styles.css?v={ASSET_V['css']}">
{preload}
<script>document.documentElement.classList.add('js');setTimeout(function(){{if(!window.gsap)document.documentElement.classList.add('no-anim')}},3000)</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js" defer></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/ScrollTrigger.min.js" defer></script>
<script src="/assets/js/main.js?v={ASSET_V['js']}" defer></script>
{ld}
</head>
<body>
{header(active)}
<main id="main">
{main}
</main>
{footer()}
</body>
</html>
'''
    dest = OUT / path if path.endswith('.html') else OUT / path / 'index.html'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(re.sub(r'\n{2,}', '\n', doc), encoding='utf-8')
    if not noindex:
        PAGES.append(canonical)


# ============================================================================
# PAGES
# ============================================================================
def home():
    poster = img_url('before-after/two-car-garage-before', 800)
    hero = f'''<section class="hero" aria-labelledby="hero-title">
  <svg class="leaf-deco" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width=".6" aria-hidden="true"><path d="{LEAF_PATH}"/></svg>
  <div class="container hero-grid">
    <div class="hero-copy">
      <span class="eyebrow" data-hero>Junk removal &amp; cleanouts · Wichita, KS</span>
      <h1 id="hero-title"><span class="line"><span>Less junk.</span></span><span class="line"><span class="accent">More space.</span></span></h1>
      <p class="lead" data-hero>Declutter clears out the junk, organizes what stays, and leaves your space swept clean — usually in a single visit. Clear, upfront pricing and no hidden fees.</p>
      <div class="hero-actions" data-hero>
        <a class="btn btn-primary btn-magnetic" href="/contact/">Get a free quote{icon('arrow', 'ic-arrow')}</a>
        <a class="btn btn-ghost" href="tel:{SITE['tel']}">{icon('phone')}{SITE['phone']}</a>
      </div>
      <ul class="hero-ticks" data-hero>
        <li>{icon('shield')}Licensed &amp; insured</li>
        <li>{icon('calendar')}Same-week service</li>
        <li>{icon('tag')}Upfront pricing</li>
      </ul>
    </div>
    <div class="hero-visual">
      <div class="video-card">
        <video data-hero-video data-src="/assets/video/garage-timelapse.mp4" poster="{poster}" muted loop playsinline preload="none" aria-label="Time-lapse of the Declutter crew clearing a packed two-car garage in Wichita"></video>
        <span class="tag video-tag"><span class="dot"></span>Real job · Wichita</span>
        <button class="video-toggle" type="button" aria-pressed="false" aria-label="Pause video">{icon('pause', 'ic-pause')}{icon('play', 'ic-play')}</button>
        <div class="video-hud" aria-hidden="true">
          <div class="video-hud-row"><span>Before</span><span class="after">After</span></div>
          <div class="video-progress"><span></span></div>
        </div>
      </div>
      <div class="chip-float chip-float--a"><span class="chip-ic">{icon('clock')}</span><div><strong>Cleared in one visit</strong><span>Two-car garage, start to sweep</span></div></div>
      <div class="chip-float chip-float--b"><span class="chip-ic">{icon('star')}</span><div><strong>5-star rated</strong><span>on Google</span></div></div>
    </div>
  </div>
</section>'''

    trust = f'''<section class="trust" aria-label="Why homeowners choose Declutter">
  <div class="container trust-grid">
    <div class="trust-item" data-reveal>{icon('shield')}<div><strong>Licensed &amp; insured</strong><span>Your home is protected</span></div></div>
    <div class="trust-item" data-reveal>{icon('tag')}<div><strong>Upfront pricing</strong><span>A clear quote before we start</span></div></div>
    <div class="trust-item" data-reveal>{icon('calendar')}<div><strong>Same-week service</strong><span>Same-day when we can</span></div></div>
    <div class="trust-item" data-reveal>{icon('recycle')}<div><strong>Donation &amp; disposal</strong><span>Handled the right way</span></div></div>
  </div>
</section>'''

    services = f'''<section class="section" id="services" aria-labelledby="svc-title">
  <div class="container">
    <div class="section-head section-head--split">
      <div style="display:grid;gap:18px">
        <span class="eyebrow" data-reveal>Our services</span>
        <h2 class="h2" id="svc-title" data-split>What can we help you clear out?</h2>
      </div>
      <p class="lead" data-reveal>From a single couch to a whole property, one crew handles the lifting, loading, hauling and clean-up.</p>
    </div>
    {svc_cards()}
  </div>
</section>'''

    pairs = ba_pairs()
    strip_photos = [
        ('crew-trailer-driveway', 'A smiling Declutter crew member standing beside the green Declutter dump trailer in a driveway'),
        ('trailer-dumping', 'The Declutter dump trailer tipped up, emptying a load'),
        ('crew-hauling-wood', 'A Declutter crew member wheeling away an old wooden structure'),
        ('demolition-load', 'The Declutter dump trailer full of torn-out deck boards'),
        ('crew-mini-loader', 'A Declutter crew member running a tracked mini loader in a backyard'),
        ('service-hot-tub', 'Crew member cutting down a hot tub with a reciprocating saw'),
        ('crew-vests', 'Two Declutter crew members in branded safety vests at the transfer station'),
        ('service-junk', 'Crew carrying a worn-out couch down a ramp'),
        ('garage-after-wide', 'A two-car garage nearly empty after a cleanout'),
        ('crew-member', 'A Declutter crew member on a garage cleanout job'),
    ]
    strip = ''.join(
        f'<figure class="strip-item">{img(n, a, "(min-width: 760px) 30vw, 70vw")}</figure>'
        for n, a in strip_photos if find_photo(n))
    results = f'''<section class="section surface" id="results" aria-labelledby="results-title">
  <div class="container">
    <div class="section-head section-head--split">
      <div style="display:grid;gap:18px">
        <span class="eyebrow" data-reveal>Real results</span>
        <h2 class="h2" id="results-title" data-split>Drag to see the difference.</h2>
      </div>
      <p class="lead" data-reveal>These are our jobs, not stock photos: before we showed up, and after we left.</p>
    </div>
    <div class="ba-grid">{''.join(ba(p) for p in pairs)}</div>
  </div>
  <div data-scroller style="margin-top:clamp(56px,8vw,96px)">
    <div class="container section-head section-head--split" style="margin-bottom:28px">
      <h3 class="h3" data-reveal>On the job around Wichita</h3>
      <div class="strip-controls" data-reveal>
        <button class="icon-btn" type="button" data-dir="-1" aria-label="Scroll photos left">{icon('arrow-left')}</button>
        <button class="icon-btn" type="button" data-dir="1" aria-label="Scroll photos right">{icon('arrow')}</button>
      </div>
    </div>
    <div class="strip" data-track tabindex="0" aria-label="Photos from recent jobs">{strip}</div>
  </div>
</section>'''

    process_steps = [
        ('Show us what needs to go', 'Send a few photos by text or through our quote form — or schedule a free estimate.'),
        ('Get your upfront price', "We'll give you a clear quote before any work begins. No hidden fees, no surprises."),
        ('We do the heavy lifting', 'Our crew removes, loads and hauls everything away. You just point.'),
        ('Enjoy your space again', 'We clean up behind ourselves and leave you with a clutter-free space.'),
    ]
    steps = ''.join(f'''<li class="step" data-reveal><span class="step-num">{i + 1}</span><h3 class="h3">{t}</h3><p>{d}</p></li>'''
                    for i, (t, d) in enumerate(process_steps))
    process = f'''<section class="section paper" id="how-it-works" aria-labelledby="process-title">
  <div class="container process-grid">
    <div class="section-head">
      <span class="eyebrow" data-reveal>Simple process</span>
      <h2 class="h2" id="process-title" data-split>Getting started is easy.</h2>
      <p class="lead" data-reveal>Four steps, usually one visit. Most customers go from first text to empty garage within the same week.</p>
      <div data-reveal style="margin-top:12px"><a class="btn btn-dark" href="/contact/">Start with a few photos{icon('arrow', 'ic-arrow')}</a></div>
    </div>
    <ol class="steps"><span class="steps-line" aria-hidden="true"><i></i></span>{steps}</ol>
  </div>
</section>'''

    crew = f'''<section class="section" aria-labelledby="crew-title">
  <div class="container split">
    <figure class="video-figure" data-reveal>
      <div class="video-block"><video src="/assets/video/pavilion-job.mp4" poster="{img_url('pavilion-poster', 800)}" controls playsinline preload="none" aria-label="Preven from Declutter introduces a deck and pavilion removal, from start to finish"></video></div>
      <figcaption class="muted">Watch a deck and pavilion come down, start to finish.</figcaption>
    </figure>
    <div>
      <span class="eyebrow" data-reveal>Local crew</span>
      <h2 class="h2" id="crew-title" data-split style="margin-top:18px">More than junk removal. We're here to help.</h2>
      <p class="lead" data-reveal style="margin-top:22px">Clearing out a garage, a home or a rental can feel overwhelming. Our goal is to make it easy — from the first message to the final walkthrough.</p>
      <ul class="feature-list">
        <li data-reveal><span class="fi">{icon('clock')}</span><div><strong>We show up on time</strong><p>And we communicate clearly the whole way through.</p></div></li>
        <li data-reveal><span class="fi">{icon('home')}</span><div><strong>We respect your home</strong><p>Your property is treated the way we'd want ours treated.</p></div></li>
        <li data-reveal><span class="fi">{icon('pin')}</span><div><strong>We're local</strong><p>Building our reputation in Wichita one cleanout at a time.</p></div></li>
      </ul>
      <div data-reveal style="margin-top:36px"><a class="link-arrow" href="/about/">Read our story{icon('arrow')}</a></div>
    </div>
  </div>
</section>'''

    disposal = f'''<section class="section surface" aria-labelledby="disposal-title">
  <div class="container split split--rev">
    <div class="media-stack" data-reveal>
      <div class="media-main" data-parallax>{img('trailer-dumping', 'The Declutter dump trailer emptying a load at a local transfer station', '(min-width: 960px) 45vw, 100vw')}</div>
    </div>
    <div>
      <span class="eyebrow" data-reveal>Donation &amp; disposal</span>
      <h2 class="h2" id="disposal-title" data-split style="margin-top:18px">Out of your home. Off your mind.</h2>
      <p class="lead" data-reveal style="margin-top:22px">We don't just move your junk out of sight. Items in good shape are donated when possible, and everything else goes to proper disposal facilities — never dumped where it doesn't belong.</p>
      <ul class="checks" style="margin-top:30px">
        <li data-reveal><span class="ci">{icon('check')}</span>Usable items donated when possible</li>
        <li data-reveal><span class="ci">{icon('check')}</span>Hauled to proper Wichita-area facilities</li>
        <li data-reveal><span class="ci">{icon('check')}</span>Disposal included in your upfront price</li>
      </ul>
    </div>
  </div>
</section>'''

    if REVIEWS:
        cards = ''.join(f'''<article class="review"><div class="stars" aria-label="5 out of 5 stars">{icon('star') * 5}</div>
<blockquote>“{esc(r['quote'])}”</blockquote><footer><strong>{esc(r['name'])}</strong>{esc(r.get('where', ''))}</footer></article>''' for r in REVIEWS)
        review_block = f'''<div data-scroller style="margin-top:32px">
  <div class="review-track" data-track tabindex="0" aria-label="Customer reviews">{cards}</div>
  <div class="strip-controls" style="margin-top:20px"><button class="icon-btn" type="button" data-dir="-1" aria-label="Previous review">{icon('arrow-left')}</button><button class="icon-btn" type="button" data-dir="1" aria-label="Next review">{icon('arrow')}</button></div>
</div>'''
    else:
        review_block = ''
    reviews = f'''<section class="section" aria-labelledby="reviews-title">
  <div class="container">
    <div class="rating-panel" data-reveal>
      <div><div class="rating-score">5.0</div><div class="stars" aria-label="Rated 5 out of 5 stars">{icon('star') * 5}</div></div>
      <div class="rating-copy">
        <span class="eyebrow">Reviews</span>
        <h2 class="h3" id="reviews-title" style="font-size:clamp(1.5rem,2.6vw,2.1rem)">Rated 5 stars on Google by Wichita homeowners.</h2>
        <p>We earn every review by treating each customer like they're our only one. See what our neighbors are saying.</p>
      </div>
      <a class="btn btn-ghost" href="{SITE['google']}" rel="noopener">Read our Google reviews{icon('arrow', 'ic-arrow')}</a>
    </div>
    {review_block}
  </div>
</section>'''

    area_links = ''.join(f'<a href="/areas/{a["slug"]}/">{a["name"]}{icon("arrow")}</a>' for a in AREAS)
    areas = f'''<section class="section surface" id="areas" aria-labelledby="areas-title">
  <div class="container areas-grid">
    <div>
      <span class="eyebrow" data-reveal>Service area</span>
      <h2 class="h2" id="areas-title" data-split style="margin-top:18px">Proudly serving Wichita &amp; nearby towns.</h2>
      <p class="lead" data-reveal style="margin-top:22px">Based in Wichita and serving the surrounding communities. Don't see your town? Call us — there's a good chance we can still help.</p>
      <nav class="area-links" aria-label="Service areas" data-reveal>{area_links}</nav>
    </div>
    {area_map()}
  </div>
</section>'''

    faq = f'''<section class="section paper" id="faq" aria-labelledby="faq-title">
  <div class="container faq-grid">
    <div class="section-head">
      <span class="eyebrow" data-reveal>FAQ</span>
      <h2 class="h2" id="faq-title" data-split>Questions, answered.</h2>
      <div class="contact-card" data-reveal>
        <p style="color:var(--ink-muted)">Still wondering about something?</p>
        <a href="tel:{SITE['tel']}">{icon('phone')}{SITE['phone']}</a>
        <a href="mailto:{SITE['email']}">{icon('mail')}{SITE['email']}</a>
      </div>
    </div>
    {faq_list(FAQS)}
  </div>
</section>'''

    main = hero + trust + services + christmas_section() + what_we_take() + results + process + crew + disposal + reviews + areas + faq + cta_band()
    page('', 'Junk Removal & Garage Cleanouts in Wichita, KS | Declutter',
         'Wichita junk removal crew for garages, furniture, hot tubs, demolition, dumpster rentals and whole-property cleanouts. Upfront pricing, same-week service, licensed & insured. Free quote: (316) 749-8109.',
         main, schema=[business_schema(), faq_schema(FAQS)],
         preload=f'<link rel="preload" as="image" href="{poster}">' if poster else '')


def services_index():
    trail = [('Home', '/'), ('Services', '/services/')]
    main = f'''<section class="page-hero">
  <div class="container page-hero-copy">
    {crumbs(trail)}
    <span class="eyebrow">Services</span>
    <h1 class="h1" data-split>Whatever needs to go, we'll haul it.</h1>
    <p class="lead" data-reveal>House and estate cleanouts, junk removal, dumpster rentals and demolition across Wichita and nearby towns — with clear upfront pricing and a crew that cleans up after itself.</p>
  </div>
</section>
<section class="section" style="padding-top:0"><div class="container">{svc_cards('h2')}</div></section>
{what_we_take()}
{cta_band()}'''
    page('services/', 'Junk Removal Services in Wichita, KS | Declutter',
         'House and estate cleanouts, junk removal, dumpster rentals and demolition in Wichita, KS. Garages, hot tubs, furniture and more.',
         main, active='services', schema=[crumbs_schema(trail)])


def quote_link(s):
    """Garage and hot tub pages pick their main service and note the specific job."""
    return f"{s['parent']}&amp;job={s['name'].replace(' ', '+')}" if s.get('parent') else s['key']


def service_page(s):
    trail = [('Home', '/'), ('Services', '/services/'), (s['name'], f'/services/{s["slug"]}/')]
    included = ''.join(f'<li data-reveal><span class="ci">{icon("check")}</span>{esc(t)}</li>' for t in s['included'])
    chips = ''.join(f'<span class="chip">{esc(t)}</span>' for t in s['good_for'])
    others = ''.join(f'<a class="link-tile" href="/services/{o["slug"]}/">{o["name"]}{icon("arrow")}</a>' for o in sorted(SERVICES, key=lambda o: o.get('parent') != s['key']) if o is not s and (not o.get('parent') or o['parent'] == s['key']))
    area_tiles = ''.join(f'<a class="link-tile" href="/areas/{a["slug"]}/">{s["name"].split(" &")[0]} in {a["name"]}{icon("arrow")}</a>' for a in AREAS[:6])
    faqs = s.get('faqs') or [FAQS[0], FAQS[3], FAQS[1], FAQS[5]]
    steps = s.get('steps') or [
        ('Send photos', 'Text us or use the quote form.'), ('Get your price', 'Clear and upfront, before work begins.'),
        ('We haul it', 'All lifting, loading and hauling.'), ('Enjoy the space', 'We sweep up before we leave.')]
    step_items = ''.join(f'<li data-reveal><strong>{esc(t)}</strong><p>{esc(d)}</p></li>' for t, d in steps)
    if s.get('video'):
        proof = (f'<div class="video-figure" data-reveal><div class="video-block"><video src="/assets/video/{s["video"]}.mp4" poster="{img_url(s["video_poster"], 800)}" '
                 f'controls playsinline preload="none" aria-label="Video of a {esc(s["name"]).lower()} job from start to finish"></video></div></div>')
    else:
        proof = ba(s['ba'], ratio='4 / 4.2') if s.get('ba') else (
            f'<div class="media-main" data-reveal>{img(s["photo2"], s["photo2_alt"], "(min-width: 980px) 45vw, 100vw")}</div>')
    cta = cta_band(*s['cta'], href=f"/contact/?service={s['key']}") if s.get('cta') else cta_band()
    badge = f'<span class="eyebrow">{icon(s["icon"])} {s["name"]} · Wichita, KS</span>'
    if s.get('logo'):
        badge = f'<img class="xmas-logo" src="/assets/brand/christmas-logo.webp" alt="Declutter Christmas Lights" width="{XMAS_LOGO["w"]}" height="{XMAS_LOGO["h"]}">'
    gallery = ''
    if s.get('gallery'):
        shots = ''.join(f'<figure data-reveal>{img(n, alt, "(min-width: 900px) 33vw, 100vw")}</figure>' for n, alt in s['gallery'])
        gallery = f'''<section class="section section--tight">
  <div class="container">
    <div class="section-head"><span class="eyebrow" data-reveal>Our work</span><h2 class="h2" data-split>Real homes we've lit up.</h2></div>
    <div class="shot-grid">{shots}</div>
  </div>
</section>
'''
    main = f'''<section class="page-hero">
  <div class="container page-hero-grid">
    <div class="page-hero-copy">
      {crumbs(trail)}
      {badge}
      <h1 class="h1" data-split>{s['name']}</h1>
      <p class="lead" data-reveal>{esc(s['tagline'])}</p>
      <div class="hero-actions" data-reveal>
        <a class="btn btn-primary btn-magnetic" href="/contact/?service={quote_link(s)}">Get a free quote{icon('arrow', 'ic-arrow')}</a>
        <a class="btn btn-ghost" href="tel:{SITE['tel']}">{icon('phone')}{SITE['phone']}</a>
      </div>
    </div>
    <div class="page-hero-media" data-reveal data-parallax>{img(s.get('hero', s['photo']), s.get('hero_alt', s['photo_alt']), '(min-width: 980px) 42vw, 100vw', eager=True)}</div>
  </div>
</section>
<section class="section surface">
  <div class="container two-col">
    <div>
      <span class="eyebrow" data-reveal>How we help</span>
      <h2 class="h2" data-split style="margin-top:18px">What's included</h2>
      <p class="lead" data-reveal style="margin:22px 0 30px">{esc(s['intro'])}</p>
      <ul class="checks">{included}</ul>
    </div>
    <div style="display:grid;gap:20px;align-content:start">
      <div class="card" data-reveal><h3 class="h3">Great for</h3><div class="chips">{chips}</div></div>
      {proof}
    </div>
  </div>
</section>
{gallery}<section class="section section--tight">
  <div class="container">
    <div class="section-head"><span class="eyebrow" data-reveal>How it works</span><h2 class="h2" data-split>{s.get("steps_title", "Four steps. Usually one visit.")}</h2></div>
    <ol class="mini-steps">
      {step_items}
    </ol>
  </div>
</section>
<section class="section surface">
  <div class="container faq-grid">
    <div class="section-head"><span class="eyebrow" data-reveal>FAQ</span><h2 class="h2" data-split>Good to know</h2></div>
    {faq_list(faqs, dark=True)}
  </div>
</section>
<section class="section section--tight">
  <div class="container">
    <h2 class="h3" data-reveal style="margin-bottom:22px">Other services</h2>
    <div class="link-grid" data-reveal>{others}</div>
    <h2 class="h3" data-reveal style="margin:48px 0 22px">Serving nearby</h2>
    <div class="link-grid" data-reveal>{area_tiles}</div>
  </div>
</section>
{cta}'''
    svc_schema = {'@context': 'https://schema.org', '@type': 'Service', 'name': s['name'], 'serviceType': s['name'],
                  'description': s['intro'], 'provider': {'@id': SITE['url'] + '/#business'},
                  'areaServed': [f'{a["name"]}, KS' for a in AREAS], 'url': f'{SITE["url"]}/services/{s["slug"]}/'}
    page(f'services/{s["slug"]}/', s.get('title', f'{s["name"]} in Wichita, KS | Declutter'), s['meta'], main,
         active='services', schema=[business_schema(), svc_schema, faq_schema(faqs), crumbs_schema(trail)])


def areas_index():
    trail = [('Home', '/'), ('Service Areas', '/areas/')]
    area_links = ''.join(f'<a href="/areas/{a["slug"]}/">{a["name"]}{icon("arrow")}</a>' for a in AREAS)
    main = f'''<section class="page-hero">
  <div class="container areas-grid">
    <div class="page-hero-copy">
      {crumbs(trail)}
      <span class="eyebrow">Service areas</span>
      <h1 class="h1" data-split>Wichita &amp; nearby towns.</h1>
      <p class="lead" data-reveal>Based in Wichita and serving the surrounding communities. Pick your town, or just call — if you're near Wichita, there's a good chance we can help.</p>
      <nav class="area-links" aria-label="Service areas" data-reveal style="width:100%">{area_links}</nav>
    </div>
    {area_map()}
  </div>
</section>
{cta_band()}'''
    page('areas/', 'Service Areas — Junk Removal Near Wichita, KS | Declutter',
         'Declutter serves Wichita, Derby, Andover, Maize, Park City, Bel Aire, Haysville and Goddard, KS with junk removal and cleanouts.',
         main, active='areas', schema=[business_schema(), crumbs_schema(trail)])


def area_page(a):
    trail = [('Home', '/'), ('Service Areas', '/areas/'), (a['name'], f'/areas/{a["slug"]}/')]
    svc_tiles = ''.join(f'<a class="link-tile" href="/services/{s["slug"]}/">{s["name"]}{icon("arrow")}</a>' for s in LISTED_SERVICES)
    nearby = ''.join(f'<a class="link-tile" href="/areas/{o["slug"]}/">{o["name"]}{icon("arrow")}</a>' for o in AREAS if o is not a)
    faqs = [FAQS[0], FAQS[1], FAQS[2], FAQS[6]]
    main = f'''<section class="page-hero">
  <div class="container areas-grid">
    <div class="page-hero-copy">
      {crumbs(trail)}
      <span class="eyebrow">{icon('pin')} {a['name']}, Kansas</span>
      <h1 class="h1" data-split>Junk removal in {a['name']}, KS</h1>
      <p class="lead" data-reveal>{esc(a['intro'])}</p>
      <div class="hero-actions" data-reveal>
        <a class="btn btn-primary btn-magnetic" href="/contact/">Get a free quote{icon('arrow', 'ic-arrow')}</a>
        <a class="btn btn-ghost" href="tel:{SITE['tel']}">{icon('phone')}{SITE['phone']}</a>
      </div>
      <ul class="hero-ticks" data-reveal>
        <li>{icon('shield')}Licensed &amp; insured</li><li>{icon('calendar')}Same-week service</li><li>{icon('tag')}Upfront pricing</li>
      </ul>
    </div>
    {area_map(current=a['slug'])}
  </div>
</section>
<section class="section surface">
  <div class="container">
    <div class="section-head"><span class="eyebrow" data-reveal>Services in {a['name']}</span><h2 class="h2" data-split>How we can help in {a['name']}</h2></div>
    <div class="link-grid" data-reveal>{svc_tiles}</div>
    <div class="ba-grid" style="margin-top:clamp(48px,6vw,80px)">{''.join(ba(p) for p in ('garage-packed', 'hot-tub-removal'))}</div>
  </div>
</section>
<section class="section">
  <div class="container faq-grid">
    <div class="section-head"><span class="eyebrow" data-reveal>FAQ</span><h2 class="h2" data-split>Questions from {a['name']} homeowners</h2></div>
    {faq_list(faqs, dark=True)}
  </div>
</section>
<section class="section section--tight surface">
  <div class="container"><h2 class="h3" data-reveal style="margin-bottom:22px">Also serving</h2><div class="link-grid" data-reveal>{nearby}</div></div>
</section>
{cta_band()}'''
    page(f'areas/{a["slug"]}/', f'Junk Removal in {a["name"]}, KS | Declutter',
         f'Junk removal, garage cleanouts, hot tub removal and property cleanouts in {a["name"]}, KS. Upfront pricing, same-week service. Call (316) 749-8109.',
         main, active='areas', schema=[business_schema(), faq_schema(faqs), crumbs_schema(trail)])


def about():
    trail = [('Home', '/'), ('Our Story', '/about/')]
    reasons = [
        ('heart', 'We serve with passion', 'We genuinely care about the work we do and the people we do it for. Every job matters, whether it\'s one item or an entire property.'),
        ('home', 'We treat your home with respect', 'Your property is treated like we\'d want our own homes treated — carefully and respectfully.'),
        ('sparkles', 'We keep it simple', 'Clear communication, straightforward estimates, and no unnecessary headaches.'),
        ('zap', 'We work hard', 'When we show up, we\'re there to get the job done right and leave you with a space you can finally enjoy again.'),
        ('pin', 'We\'re local', 'We\'re building our reputation right here in the Wichita community, one customer and one cleanout at a time.'),
        ('star', 'We earn every review', 'We\'re proud to be rated 5 stars on Google — because we treat every customer like they\'re our only one.'),
    ]
    rs = ''.join(f'<li data-reveal><span class="fi">{icon(i)}</span><div><strong>{t}</strong><p>{d}</p></div></li>' for i, t, d in reasons)
    crew_poster = img_url('crew-member', 800)
    video = ''
    if (PHOTOS / 'video' / 'crew-intro.mp4').exists():
        video = f'''<div class="video-block" data-reveal><video src="/assets/video/crew-intro.mp4" poster="{crew_poster}" controls playsinline preload="none" aria-label="Meet a member of the Declutter crew"></video></div>'''
    main = f'''<section class="page-hero">
  <div class="container page-hero-grid">
    <div class="page-hero-copy">
      {crumbs(trail)}
      <span class="eyebrow">Our story</span>
      <h1 class="h1" data-split>More than junk removal. We're here to help.</h1>
      <p class="lead" data-reveal>The Declutter Team started with a simple idea: work hard, treat people right, and leave every space better than we found it.</p>
    </div>
    <div class="page-hero-media" data-reveal data-parallax>{img('crew-team', 'The Declutter crew giving a thumbs up in front of a fully loaded box truck after a Wichita cleanout', '(min-width: 980px) 42vw, 100vw', eager=True)}</div>
  </div>
</section>
<section class="section surface">
  <div class="container split">
    <div class="prose">
      <span class="eyebrow" data-reveal>Who we are</span>
      <h2 class="h2" data-split style="margin:18px 0 28px">A local team that shows up.</h2>
      <p data-reveal>We know that clearing out a garage, home, rental property, or unwanted belongings can feel overwhelming. Sometimes it's just clutter that's piled up over the years. Other times, it comes during a move, a life change, or a fresh start. Whatever the reason, our goal is to make the process as easy and stress-free as possible.</p>
      <p data-reveal>We're a local team that believes in showing up on time, communicating clearly, respecting your property, and putting real effort into every job we take on. We're not here just to haul things away — we want every customer to feel taken care of from the first message to the final walkthrough.</p>
    </div>
    {video or f'<div class="media-main" data-reveal>{img("crew-member", "A Declutter crew member", "(min-width: 960px) 45vw, 100vw")}</div>'}
  </div>
</section>
<section class="section">
  <div class="container">
    <div class="media-wide" data-reveal>{img('crew-group', 'Four members of the Declutter crew beside the truck and trailer', '(min-width: 1240px) 1000px, 100vw')}</div>
    <div class="section-head"><span class="eyebrow" data-reveal>Why Declutter</span><h2 class="h2" data-split>Why trust the Declutter Team?</h2></div>
    <ul class="feature-list" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:36px 48px;margin-top:0">{rs}</ul>
  </div>
</section>
<section class="section surface">
  <div class="container split split--rev">
    <div class="media-stack" data-reveal>
      <div class="media-main" data-parallax>{img('trailer-loaded', 'The Declutter dump trailer loaded up at a local transfer station', '(min-width: 960px) 45vw, 100vw')}</div>
      <div class="media-sub">{img('service-hot-tub', 'Cutting down an old hot tub', '(min-width: 960px) 20vw, 44vw')}</div>
    </div>
    <div>
      <span class="eyebrow" data-reveal>Donation &amp; disposal</span>
      <h2 class="h2" data-split style="margin-top:18px">We finish the job — all the way.</h2>
      <p class="lead" data-reveal style="margin-top:22px">Usable items get donated when possible. Everything else goes to proper disposal facilities. And before we leave your place, we sweep up.</p>
    </div>
  </div>
</section>
{cta_band()}'''
    page('about/', 'Our Story | Declutter Junk Removal — Wichita, KS',
         'Meet the Declutter Team — a local Wichita junk removal crew that shows up on time, respects your home, and leaves every space better than we found it.',
         main, active='about', schema=[business_schema(), crumbs_schema(trail)])


def contact():
    trail = [('Home', '/'), ('Free Quote', '/contact/')]
    svc_opts = ''.join(
        f'<label class="opt"><input type="radio" name="service" value="{esc(s["name"])}" data-key="{s["key"]}"{" required" if i == 0 else ""}><span>{icon(s["icon"])}{s["name"]}</span></label>'
        for i, s in enumerate(LISTED_SERVICES))
    svc_opts += f'<label class="opt"><input type="radio" name="service" value="Something else" data-key="other"><span>{icon("dots")}Something else</span></label>'
    drops = ''.join(f'''<label class="drop"><input type="file" name="photo{i}" accept="image/*" aria-label="Photo {i}"><span class="drop-ui">{icon('camera')}Add photo</span><span class="drop-name"></span></label>''' for i in (1, 2, 3))
    main = f'''<section class="page-hero" style="padding-bottom:clamp(32px,4vw,48px)">
  <div class="container page-hero-copy">
    {crumbs(trail)}
    <span class="eyebrow">Free quote</span>
    <h1 class="h1" data-split>Let's clear it out.</h1>
    <p class="lead" data-reveal>Tell us what needs to go and add a few photos. We'll get back to you with a clear, upfront price — free, with no obligation.</p>
  </div>
</section>
<section class="section" style="padding-top:0">
  <div class="container quote-layout">
    <div class="quote-card" data-reveal>
      <form id="quote-form" name="quote" method="POST" action="{SITE['form_endpoint']}" enctype="multipart/form-data">
        <p class="hp" aria-hidden="true"><label>Leave blank <input name="_honey" tabindex="-1" autocomplete="off"></label></p>
        <div class="qf-top js-only" style="display:grid">
          <div class="qf-meta"><span class="qf-count" aria-live="polite">Step 1 of 3</span><span class="qf-title muted">What do you need?</span></div>
          <div class="qf-progress"><span></span></div>
        </div>

        <fieldset class="qf-step is-active" data-title="What do you need?">
          <legend>What can we help with?</legend>
          <div class="field">
            <div class="opts opts--2" role="radiogroup" aria-label="Service">{svc_opts}</div>
            <p class="field-error">Please choose a service.</p>
          </div>
          <div class="field">
            <label for="details">Tell us about the job <span class="opt-label">(optional)</span></label>
            <textarea class="input" id="details" name="details" placeholder="e.g. old couch, two mattresses, and a garage full of boxes"></textarea>
          </div>
          <div class="field">
            <span class="label">Photos <span class="opt-label">(optional, up to 3)</span></span>
            <div class="drops">{drops}</div>
            <span class="hint">Photos help us give you an accurate price, fast.</span>
          </div>
          <div class="qf-nav js-only"><button class="btn btn-primary" type="button" data-next>Next{icon('arrow', 'ic-arrow')}</button></div>
        </fieldset>

        <fieldset class="qf-step" data-title="Where & when">
          <legend>Where and when?</legend>
          <div class="field">
            <label for="address">Address or ZIP code</label>
            <input class="input" id="address" name="address" autocomplete="street-address" required>
            <p class="field-error">Please add an address or ZIP so we know where to go.</p>
          </div>
          <div class="field">
            <label for="timing">When do you need us?</label>
            <select class="input" id="timing" name="timing">
              <option>As soon as possible</option><option>This week</option><option>In the next 2 weeks</option><option>I'm flexible</option>
            </select>
          </div>
          <div class="qf-nav js-only"><button class="btn btn-ghost" type="button" data-prev>{icon('arrow-left')}Back</button><button class="btn btn-primary" type="button" data-next>Next{icon('arrow', 'ic-arrow')}</button></div>
        </fieldset>

        <fieldset class="qf-step" data-title="Your details">
          <legend>How do we reach you?</legend>
          <div class="field">
            <label for="name">Your name</label>
            <input class="input" id="name" name="name" autocomplete="name" required>
            <p class="field-error">Please add your name.</p>
          </div>
          <div class="row-2">
            <div class="field">
              <label for="phone">Phone</label>
              <input class="input" id="phone" name="phone" type="tel" autocomplete="tel" inputmode="tel" pattern="([^0-9]*[0-9]){{10,}}[^0-9]*" title="10-digit phone number" required>
              <p class="field-error">Please add a 10-digit phone number.</p>
            </div>
            <div class="field">
              <label for="email">Email <span class="opt-label">(optional)</span></label>
              <input class="input" id="email" name="email" type="email" autocomplete="email">
              <p class="field-error">That email doesn't look quite right.</p>
            </div>
          </div>
          <div class="field">
            <span class="label">Best way to reach you</span>
            <div class="opts opts--3" role="radiogroup" aria-label="Contact preference">
              <label class="opt"><input type="radio" name="contact_pref" value="Text" checked><span>{icon('message')}Text</span></label>
              <label class="opt"><input type="radio" name="contact_pref" value="Call"><span>{icon('phone')}Call</span></label>
              <label class="opt"><input type="radio" name="contact_pref" value="Email"><span>{icon('mail')}Email</span></label>
            </div>
          </div>
          <div class="qf-nav"><button class="btn btn-ghost js-only" type="button" data-prev>{icon('arrow-left')}Back</button><button class="btn btn-primary" type="submit"><span>Send my quote request</span>{icon('arrow', 'ic-arrow')}</button></div>
          <div class="qf-fail" role="alert" tabindex="-1" hidden>
            <p><strong>Your request didn't go through.</strong> <span data-fail-text></span></p>
            <div class="qf-fail-actions">
              <a class="btn btn-primary btn-sm" data-fail-sms href="sms:{SITE['tel']}">{icon('message')}Text it to us</a>
              <a class="btn btn-ghost btn-sm" href="tel:{SITE['tel']}">{icon('phone')}Call {SITE['phone']}</a>
            </div>
          </div>
          <p class="qf-fine">Free and no obligation. We'll only use your info to reply about this job.</p>
        </fieldset>
      </form>
    </div>
    <aside class="quote-aside card" data-reveal>
      <h2 class="h3">What happens next</h2>
      <ol class="aside-list">
        <li><span class="n">1</span><p>We review your details and photos.</p></li>
        <li><span class="n">2</span><p>You get a clear, upfront price — no hidden fees.</p></li>
        <li><span class="n">3</span><p>We schedule a time that works, often the same week.</p></li>
      </ol>
      <div class="contact-lines">
        <p class="muted" style="font-size:.9rem">Rather talk? We're a call or text away.</p>
        <a href="tel:{SITE['tel']}">{icon('phone')}Call {SITE['phone']}</a>
        <a href="sms:{SITE['tel']}">{icon('message')}Text photos to {SITE['phone']}</a>
        <a href="mailto:{SITE['email']}">{icon('mail')}{SITE['email']}</a>
      </div>
    </aside>
  </div>
</section>'''
    page('contact/', 'Get a Free Junk Removal Quote | Declutter — Wichita, KS',
         'Get a free, upfront junk removal quote in Wichita, KS. Send a few photos online or call/text (316) 749-8109.',
         main, active='contact', schema=[business_schema(), crumbs_schema(trail)])


def thanks():
    main = f'''<section class="page-hero" style="min-height:70vh;display:grid;align-items:center">
  <div class="container page-hero-copy">
    <span class="eyebrow">Request received</span>
    <h1 class="h1" data-split>Thanks — we've got it.</h1>
    <p class="lead" data-reveal>We'll review your details and photos and reach out with a clear, upfront price. Need us sooner? Give us a call.</p>
    <div class="hero-actions" data-reveal><a class="btn btn-primary" href="tel:{SITE['tel']}">{icon('phone')}Call {SITE['phone']}</a><a class="btn btn-ghost" href="/">Back to home</a></div>
  </div>
</section>'''
    page('thanks/', 'Thanks! | Declutter Junk Removal', 'Your quote request was received.', main, noindex=True)


def privacy():
    """Built from PRIVACY-DRAFT.md's wording. Facebook lead forms link here."""
    parts = [
        ('What we collect', 'When you ask for a quote on our website or through a Facebook or Instagram form, we collect what you give us: your name, phone number, email, address or ZIP code, details about your project, and any photos you send. If you came from an ad, we also record which ad it was.'),
        ('How we use it', 'To contact you, prepare your estimate, schedule and complete your job, and keep our business records. We also use it to learn which ads bring in real projects.'),
        ('Text messages', 'We only send automated texts if you agree to them. Agreeing is not required to get a quote. Message and data rates may apply, and message frequency varies. Reply STOP to opt out or HELP for help. We do not share your phone number or text consent with other companies for their own marketing.'),
        ('Who can see it', 'Our team, and the companies that run our tools, such as website hosting, our customer database and messaging. If you came from a Facebook or Instagram ad, we may tell Meta that your request became a qualified lead or a booked job, using the ID number Meta gave your form. We do not sell your information.'),
        ('How long we keep it', 'As long as we need it for your project and our business records.'),
        ('Your choices', f'Call or text <a href="tel:{SITE["tel"]}">{SITE["phone"]}</a> to see, correct or delete your information, or to stop hearing from us.'),
        ('Changes', 'If we change this policy, we will post the new version on this page.'),
    ]
    body = ''.join(f'<h2 class="h3" style="margin-top:1.6em">{t}</h2><p>{b}</p>' for t, b in parts)
    main = f'''<section class="page-hero">
  <div class="container page-hero-copy">
    <h1 class="h1">Privacy policy</h1>
    <p class="lead">What {SITE['name']} in Wichita, Kansas does with the information you share with us.</p>
    <div class="prose">{body}</div>
  </div>
</section>'''
    page('privacy/', 'Privacy Policy | Declutter Junk Removal', 'How Declutter Junk Removal in Wichita, KS collects, uses and protects your information.', main)


def not_found():
    main = f'''<section class="page-hero" style="min-height:70vh;display:grid;align-items:center">
  <div class="container page-hero-copy">
    <span class="eyebrow">404</span>
    <h1 class="h1">This page got hauled away.</h1>
    <p class="lead">The page you're looking for isn't here. Let's get you back on track.</p>
    <div class="hero-actions"><a class="btn btn-primary" href="/">Go home{icon('arrow', 'ic-arrow')}</a><a class="btn btn-ghost" href="/contact/">Get a free quote</a></div>
  </div>
</section>'''
    page('404.html', 'Page not found | Declutter', 'Page not found.', main, noindex=True)


# ============================================================================
# BRAND ASSETS, STATIC FILES, SEO FILES
# ============================================================================
LOGO = {'w': 0, 'h': 0}
XMAS_LOGO = {'w': 720, 'h': 260}


def build_brand():
    dest = OUT / 'assets' / 'brand'
    dest.mkdir(parents=True, exist_ok=True)
    src = BRAND / 'logo-source.png'
    if not HAVE_PIL:
        shutil.copy2(src, dest / 'logo.png')
        LOGO.update(w=280, h=100)
        return
    im = Image.open(src).convert('RGBA')
    im = im.crop(im.getbbox())
    w = 560
    logo = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    logo.save(dest / 'logo.png', optimize=True)
    LOGO.update(w=logo.width, h=logo.height)
    xm = Image.open(BRAND / 'christmas-logo-source.png').convert('RGBA')
    xm = xm.crop(xm.getbbox())
    xm = xm.resize((720, round(xm.height * 720 / xm.width)), Image.LANCZOS)
    xm.save(dest / 'christmas-logo.webp', quality=88, method=6)
    XMAS_LOGO.update(w=xm.width, h=xm.height)

    # Favicon from the leaf
    px = im.load()
    xs, ys = [], []
    for y in range(0, im.height, 2):
        for x in range(0, im.width, 2):
            r, g, b, a = px[x, y]
            if a > 200 and g > 150 and r < 150:
                xs.append(x); ys.append(y)
    leaf = im.crop((min(xs), min(ys), max(xs) + 2, max(ys) + 2))
    # Keep only the green leaf: drop the white letters that fall inside its box
    lp = leaf.load()
    for y in range(leaf.height):
        for x in range(leaf.width):
            r, g, b, a = lp[x, y]
            if not (g > r + 25 and g > b + 25):
                lp[x, y] = (0, 0, 0, 0)
    leaf = leaf.crop(leaf.getbbox())
    for size, name in ((512, 'icon-512.png'), (192, 'icon-192.png'), (180, 'apple-touch-icon.png'), (96, 'favicon-96.png'), (48, 'favicon-48.png'), (32, 'favicon-32.png')):
        canvas = Image.new('RGBA', (size, size), (11, 14, 12, 255))
        l = leaf.copy()
        l.thumbnail((int(size * .7), int(size * .7)), Image.LANCZOS)
        canvas.alpha_composite(l, ((size - l.width) // 2, (size - l.height) // 2))
        canvas.convert('RGB').save(dest / name)
    # Classic /favicon.ico at the site root (Google and older browsers look here)
    ico = Image.open(dest / 'icon-512.png')
    ico.save(OUT / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
    (OUT / 'site.webmanifest').write_text(json.dumps({
        'name': SITE['name'], 'short_name': SITE['short'], 'start_url': '/', 'display': 'standalone',
        'background_color': '#0B0E0C', 'theme_color': '#0B0E0C',
        'icons': [{'src': '/assets/brand/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
                  {'src': '/assets/brand/icon-512.png', 'sizes': '512x512', 'type': 'image/png'}]}))

    # Social share image
    og = Image.new('RGB', (1200, 630), (11, 14, 12))
    bg = find_photo('before-after/two-car-garage-after')
    if bg:
        p = ImageOps.exif_transpose(Image.open(bg)).convert('RGB')
        p = ImageOps.fit(p, (1200, 630), Image.LANCZOS, centering=(.5, .45))
        og = Image.blend(p, Image.new('RGB', (1200, 630), (11, 14, 12)), .72)
    l = im.copy()
    l.thumbnail((760, 300), Image.LANCZOS)
    og = og.convert('RGBA')
    og.alpha_composite(l, ((1200 - l.width) // 2, (630 - l.height) // 2))
    og.convert('RGB').save(dest / 'og.jpg', quality=86)


def copy_static():
    for sub in ('css', 'js'):
        d = OUT / 'assets' / sub
        d.mkdir(parents=True, exist_ok=True)
        for f in (STATIC / sub).iterdir():
            shutil.copy2(f, d / f.name)
    ASSET_V['css'] = hashlib.md5((STATIC / 'css' / 'styles.css').read_bytes()).hexdigest()[:8]
    ASSET_V['js'] = hashlib.md5((STATIC / 'js' / 'main.js').read_bytes()).hexdigest()[:8]
    vid = PHOTOS / 'video'
    if vid.exists():
        (OUT / 'assets' / 'video').mkdir(parents=True, exist_ok=True)
        for f in vid.glob('*.mp4'):
            shutil.copy2(f, OUT / 'assets' / 'video' / f.name)


def seo_files():
    today = date.today().isoformat()
    urls = ''.join(f'<url><loc>{u}</loc><lastmod>{today}</lastmod></url>' for u in PAGES)
    (OUT / 'sitemap.xml').write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    # Google Search Console ownership file — keep it, or verification is lost
    (OUT / 'google493b3f5b095c62f2.html').write_text('google-site-verification: google493b3f5b095c62f2.html')
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {SITE["url"]}/sitemap.xml\n')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    copy_static()
    build_brand()
    home()
    services_index()
    for s in SERVICES:
        service_page(s)
    areas_index()
    for a in AREAS:
        area_page(a)
    about()
    contact()
    thanks()
    privacy()
    not_found()
    seo_files()
    missing = [n for n in ('service-garage', 'service-junk', 'service-hot-tub', 'crew-member', 'crew-vests') if not find_photo(n)]
    print(f'Built {len(PAGES)} indexable pages into {OUT}')
    if not HAVE_PIL:
        print('Note: Pillow not installed — photos copied without resizing. Run: pip3 install Pillow')
    if missing:
        print('Missing photos:', ', '.join(missing))


if __name__ == '__main__':
    main()
