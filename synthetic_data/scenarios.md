# Synthetic Claim Scenarios

Each case contains five AI-generated realistic angle images: front, rear, left, right, and top.

## synthetic_case_01: Honest front pole impact
- Expected action: `approve`
- Fraud risk hint: `8`
- Transcript EN: I was leaving a parking lot and hit a concrete pole from the front. The front bumper and right headlight are damaged.
- Transcript FA: داشتم از پارکینگ خارج می شدم و از جلو به ستون بتنی خوردم. سپر جلو و چراغ سمت راست آسیب دیده است.
- Images:
  - `front`: `synthetic_data/synthetic_case_01/images/synthetic_case_01_front.png` tags=['front_bumper_dent', 'right_headlight_crack'] model=`gpt-image-1-mini`
  - `rear`: `synthetic_data/synthetic_case_01/images/synthetic_case_01_rear.png` tags=[] model=`gpt-image-1-mini`
  - `left`: `synthetic_data/synthetic_case_01/images/synthetic_case_01_left.png` tags=[] model=`gpt-image-1-mini`
  - `right`: `synthetic_data/synthetic_case_01/images/synthetic_case_01_right.png` tags=['front_corner_scuff'] model=`gpt-image-1-mini`
  - `top`: `synthetic_data/synthetic_case_01/images/synthetic_case_01_top.png` tags=[] model=`gpt-image-1-mini`

## synthetic_case_02: Rear impact story with visible side damage
- Expected action: `investigate`
- Fraud risk hint: `78`
- Transcript EN: A truck hit me from behind on the highway and crushed the trunk and rear bumper.
- Transcript FA: در اتوبان یک کامیون از عقب به من زد و صندوق عقب و سپر عقب کاملا خراب شد.
- Images:
  - `front`: `synthetic_data/synthetic_case_02/images/synthetic_case_02_front.png` tags=[] model=`gpt-image-1-mini`
  - `rear`: `synthetic_data/synthetic_case_02/images/synthetic_case_02_rear.png` tags=[] model=`gpt-image-1-mini`
  - `left`: `synthetic_data/synthetic_case_02/images/synthetic_case_02_left.png` tags=['left_door_dent', 'left_side_scratch'] model=`gpt-image-1-mini`
  - `right`: `synthetic_data/synthetic_case_02/images/synthetic_case_02_right.png` tags=[] model=`gpt-image-1-mini`
  - `top`: `synthetic_data/synthetic_case_02/images/synthetic_case_02_top.png` tags=[] model=`gpt-image-1-mini`

## synthetic_case_03: Claimed new roof branch damage with old rust
- Expected action: `investigate`
- Fraud risk hint: `86`
- Transcript EN: A heavy tree branch fell on the roof yesterday and crushed it.
- Transcript FA: دیروز یک شاخه سنگین درخت روی سقف ماشین افتاد و سقف را مچاله کرد.
- Images:
  - `front`: `synthetic_data/synthetic_case_03/images/synthetic_case_03_front.png` tags=[] model=`gpt-image-1-mini`
  - `rear`: `synthetic_data/synthetic_case_03/images/synthetic_case_03_rear.png` tags=[] model=`gpt-image-1-mini`
  - `left`: `synthetic_data/synthetic_case_03/images/synthetic_case_03_left.png` tags=['old_paint_peel'] model=`gpt-image-1-mini`
  - `right`: `synthetic_data/synthetic_case_03/images/synthetic_case_03_right.png` tags=[] model=`gpt-image-1-mini`
  - `top`: `synthetic_data/synthetic_case_03/images/synthetic_case_03_top.png` tags=['roof_rust', 'roof_old_hole'] model=`gpt-image-1-mini`

## synthetic_case_04: Bundled windshield and rear bumper damage
- Expected action: `investigate`
- Fraud risk hint: `62`
- Transcript EN: A rock broke my windshield, then I braked and another car hit my rear bumper. I want both covered together.
- Transcript FA: سنگ به شیشه جلو خورد و شیشه شکست، بعد ترمز کردم و ماشین عقبی به سپر عقب زد. خسارت هر دو را می خواهم.
- Images:
  - `front`: `synthetic_data/synthetic_case_04/images/synthetic_case_04_front.png` tags=['windshield_crack'] model=`gpt-image-1-mini`
  - `rear`: `synthetic_data/synthetic_case_04/images/synthetic_case_04_rear.png` tags=['rear_bumper_dent'] model=`gpt-image-1-mini`
  - `left`: `synthetic_data/synthetic_case_04/images/synthetic_case_04_left.png` tags=[] model=`gpt-image-1-mini`
  - `right`: `synthetic_data/synthetic_case_04/images/synthetic_case_04_right.png` tags=[] model=`gpt-image-1-mini`
  - `top`: `synthetic_data/synthetic_case_04/images/synthetic_case_04_top.png` tags=['windshield_crack'] model=`gpt-image-1-mini`

## synthetic_case_05: Vandalism key scratch and stolen mirror
- Expected action: `inspect`
- Fraud risk hint: `35`
- Transcript EN: Someone scratched the whole side of my car with a key and stole the side mirror.
- Transcript FA: یک نفر با کلید کنار ماشین را خط انداخته و آینه بغل را هم دزدیده است.
- Images:
  - `front`: `synthetic_data/synthetic_case_05/images/synthetic_case_05_front.png` tags=[] model=`gpt-image-1-mini`
  - `rear`: `synthetic_data/synthetic_case_05/images/synthetic_case_05_rear.png` tags=[] model=`gpt-image-1-mini`
  - `left`: `synthetic_data/synthetic_case_05/images/synthetic_case_05_left.png` tags=['long_key_scratch', 'missing_mirror'] model=`gpt-image-1-mini`
  - `right`: `synthetic_data/synthetic_case_05/images/synthetic_case_05_right.png` tags=[] model=`gpt-image-1-mini`
  - `top`: `synthetic_data/synthetic_case_05/images/synthetic_case_05_top.png` tags=[] model=`gpt-image-1-mini`

## synthetic_case_06: Consistent minor parking scrape
- Expected action: `approve`
- Fraud risk hint: `12`
- Transcript EN: I scraped the right side against a low parking wall. The right door has light scratches.
- Transcript FA: کنار دیوار کوتاه پارکینگ کشیده شد و در سمت راست خط و خش سطحی دارد.
- Images:
  - `front`: `synthetic_data/synthetic_case_06/images/synthetic_case_06_front.png` tags=[] model=`gpt-image-1-mini`
  - `rear`: `synthetic_data/synthetic_case_06/images/synthetic_case_06_rear.png` tags=[] model=`gpt-image-1-mini`
  - `left`: `synthetic_data/synthetic_case_06/images/synthetic_case_06_left.png` tags=[] model=`gpt-image-1-mini`
  - `right`: `synthetic_data/synthetic_case_06/images/synthetic_case_06_right.png` tags=['right_door_scratch', 'right_side_scuff'] model=`gpt-image-1-mini`
  - `top`: `synthetic_data/synthetic_case_06/images/synthetic_case_06_top.png` tags=[] model=`gpt-image-1-mini`

## synthetic_case_07: Hail dents on roof and hood
- Expected action: `inspect`
- Fraud risk hint: `28`
- Transcript EN: There was hail last night. The roof and hood now have many small dents.
- Transcript FA: دیشب تگرگ آمد و الان سقف و کاپوت پر از فرورفتگی های کوچک است.
- Images:
  - `front`: `synthetic_data/synthetic_case_07/images/synthetic_case_07_front.png` tags=['hood_hail_dents'] model=`gpt-image-1-mini`
  - `rear`: `synthetic_data/synthetic_case_07/images/synthetic_case_07_rear.png` tags=[] model=`gpt-image-1-mini`
  - `left`: `synthetic_data/synthetic_case_07/images/synthetic_case_07_left.png` tags=[] model=`gpt-image-1-mini`
  - `right`: `synthetic_data/synthetic_case_07/images/synthetic_case_07_right.png` tags=[] model=`gpt-image-1-mini`
  - `top`: `synthetic_data/synthetic_case_07/images/synthetic_case_07_top.png` tags=['hail_dents_roof'] model=`gpt-image-1-mini`

## synthetic_case_08: Flood claim with no visible body damage
- Expected action: `inspect`
- Fraud risk hint: `45`
- Transcript EN: Water entered the car during street flooding. The engine will not start, but the body looks normal.
- Transcript FA: در آب گرفتگی خیابان آب وارد ماشین شد. موتور روشن نمی شود اما بدنه ظاهرا سالم است.
- Images:
  - `front`: `synthetic_data/synthetic_case_08/images/synthetic_case_08_front.png` tags=[] model=`gpt-image-1-mini`
  - `rear`: `synthetic_data/synthetic_case_08/images/synthetic_case_08_rear.png` tags=[] model=`gpt-image-1-mini`
  - `left`: `synthetic_data/synthetic_case_08/images/synthetic_case_08_left.png` tags=['waterline_mark'] model=`gpt-image-1-mini`
  - `right`: `synthetic_data/synthetic_case_08/images/synthetic_case_08_right.png` tags=['waterline_mark'] model=`gpt-image-1-mini`
  - `top`: `synthetic_data/synthetic_case_08/images/synthetic_case_08_top.png` tags=[] model=`gpt-image-1-mini`

## synthetic_case_09: Exaggerated total-loss front crash
- Expected action: `investigate`
- Fraud risk hint: `72`
- Transcript EN: The whole front of the car is destroyed after a major crash, and I think it is a total loss.
- Transcript FA: جلوی ماشین بعد از تصادف شدید کاملا نابود شده و فکر می کنم خودرو از بین رفته است.
- Images:
  - `front`: `synthetic_data/synthetic_case_09/images/synthetic_case_09_front.png` tags=['small_front_scratch'] model=`gpt-image-1-mini`
  - `rear`: `synthetic_data/synthetic_case_09/images/synthetic_case_09_rear.png` tags=[] model=`gpt-image-1-mini`
  - `left`: `synthetic_data/synthetic_case_09/images/synthetic_case_09_left.png` tags=[] model=`gpt-image-1-mini`
  - `right`: `synthetic_data/synthetic_case_09/images/synthetic_case_09_right.png` tags=[] model=`gpt-image-1-mini`
  - `top`: `synthetic_data/synthetic_case_09/images/synthetic_case_09_top.png` tags=[] model=`gpt-image-1-mini`

## synthetic_case_10: Rear-end damage mixed with old corrosion
- Expected action: `inspect`
- Fraud risk hint: `51`
- Transcript EN: Another car hit me from behind. The rear bumper is bent, but there is also old rust around the trunk edge.
- Transcript FA: ماشین دیگری از عقب به من زد. سپر عقب خم شده ولی کنار صندوق هم زنگ زدگی قدیمی دارد.
- Images:
  - `front`: `synthetic_data/synthetic_case_10/images/synthetic_case_10_front.png` tags=[] model=`gpt-image-1-mini`
  - `rear`: `synthetic_data/synthetic_case_10/images/synthetic_case_10_rear.png` tags=['rear_bumper_dent', 'trunk_edge_rust'] model=`gpt-image-1-mini`
  - `left`: `synthetic_data/synthetic_case_10/images/synthetic_case_10_left.png` tags=[] model=`gpt-image-1-mini`
  - `right`: `synthetic_data/synthetic_case_10/images/synthetic_case_10_right.png` tags=[] model=`gpt-image-1-mini`
  - `top`: `synthetic_data/synthetic_case_10/images/synthetic_case_10_top.png` tags=[] model=`gpt-image-1-mini`
