-- 004: no limit on how many favourite / least favourite songs a review can have.
-- Run in the Supabase SQL Editor before pushing the page that allows more than 3.
alter table public.reviews
  drop constraint if exists fav_tracks_max3,
  drop constraint if exists least_tracks_max3;
