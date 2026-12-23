//! Daily consumer demand: the inner loops of `BrandBook._serve_group`.
//!
//! Every sum, product and rounding happens in the same order as in the Python code, so both
//! versions give bit-identical results. No dependencies; Python calls it through ctypes.
use std::slice::{from_raw_parts as s, from_raw_parts_mut as m};

/// Python's `sum()` for floats since 3.12 (Neumaier's compensated summation).
fn py_sum(values: impl Iterator<Item = f64>) -> f64 {
    let (mut total, mut c) = (0.0f64, 0.0f64);
    for x in values {
        let t = total + x;
        c += if total.abs() >= x.abs() { (total - t) + x } else { (x - t) + total };
        total = t;
    }
    if c != 0.0 && c.is_finite() { total + c } else { total }
}

/// Same as `largest_remainder` in brands.py; `items` holds (weight, rank of the key).
fn largest_remainder(total: i64, items: &[(f64, u32)], out: &mut Vec<i64>, rank: &mut Vec<(f64, u32, usize)>) {
    out.clear();
    out.resize(items.len(), 0);
    if total <= 0 || items.is_empty() {
        return;
    }
    if items.len() == 1 {
        if items[0].0 > 0.0 {
            out[0] = total;
        }
        return;
    }
    let weight_sum = py_sum(items.iter().map(|i| i.0).filter(|w| *w > 0.0));
    if total == 1 {
        let (mut best, mut winner) = (-1.0, usize::MAX);
        for (i, &(w, key)) in items.iter().enumerate() {
            if w > 0.0 {
                let quota = w / weight_sum;
                if quota > best || (quota == best && key < items[winner].1) {
                    winner = i;
                    best = quota;
                }
            }
        }
        if winner != usize::MAX {
            out[winner] = 1;
        }
        return;
    }
    rank.clear();
    let mut remaining = total;
    for (i, &(w, key)) in items.iter().enumerate() {
        if w > 0.0 {
            let quota = total as f64 * w / weight_sum;
            let units = quota.floor();
            out[i] = units as i64;
            remaining -= units as i64;
            rank.push((units - quota, key, i));
        }
    }
    if rank.is_empty() || remaining == 0 {
        return;
    }
    rank.sort_unstable_by(|a, b| a.0.partial_cmp(&b.0).unwrap().then(a.1.cmp(&b.1)));
    // Python slice semantics of ranking[:remaining].
    let end = if remaining > 0 { (remaining as usize).min(rank.len()) } else { (rank.len() as i64 + remaining).max(0) as usize };
    for r in &rank[..end] {
        out[r.2] += 1;
    }
}

/// Scores of all pairs (store, brand) per preference profile; NaN = too expensive for the profile.
#[no_mangle]
pub unsafe extern "C" fn mk_pair_scores(
    pairs: usize, profiles: usize, brands: usize, stores: usize, slope: f64,
    features: *const f64, // pairs x 6: price, price score, quality, brand rep., store rep., availability
    brand: *const u32, store: *const u32,
    weights: *const f64, // profiles x 6: limit, price, quality, brand, store, availability
    age: *const u32,
    trend: *const f64, aware_brand: *const f64, // ages x brands
    aware_store: *const f64,                    // ages x stores
    catchment: *const f64,
    scores: *mut f64,
) {
    let ages = s(age, profiles);
    let n_ages = ages.iter().max().map_or(0, |a| *a as usize + 1);
    let (f, w) = (s(features, pairs * 6), s(weights, profiles * 6));
    let (brand, store) = (s(brand, pairs), s(store, pairs));
    let (trend, aware_brand) = (s(trend, n_ages * brands), s(aware_brand, n_ages * brands));
    let (aware_store, catchment) = (s(aware_store, n_ages * stores), s(catchment, stores));
    let scores = m(scores, profiles * pairs);
    for k in 0..profiles {
        let (w, a) = (&w[k * 6..k * 6 + 6], ages[k] as usize);
        for p in 0..pairs {
            let x = &f[p * 6..p * 6 + 6];
            let (b, st) = (brand[p] as usize, store[p] as usize);
            scores[k * pairs + p] = if x[0] <= w[0] * (1.0 + slope * (x[3] - 0.5)) {
                let mut score = w[1] * x[1] + w[2] * x[2] + w[3] * x[3] + w[4] * x[4] + w[5] * x[5];
                score *= trend[a * brands + b];
                score *= aware_brand[a * brands + b] * aware_store[a * stores + st];
                score *= catchment[st];
                score
            } else {
                f64::NAN
            };
        }
    }
}

/// One buying round: what every class wants per pair, and whole units per pair.
/// `wish` is what the classes want per category today, `got` what the rounds before gave them; `switching` is the share of
/// the buyers whose drink is gone that takes another one (see `category_needs` in brands.py).
/// Returns the number of pairs with demand; `order` keeps the order in which Python meets them.
#[no_mangle]
pub unsafe extern "C" fn mk_buy_round(
    pairs: usize, classes: usize, profiles: usize, cats: usize, switching: f64,
    scores: *const f64, shares: *const f64, cat: *const u32,
    profile: *const u32, wish: *const f64, unmet: *const i64, got: *const i64, alive: *const u8,
    wants: *mut f64, order: *mut u32, units: *mut i64,
) -> usize {
    let (scores, shares) = (s(scores, profiles * pairs), s(shares, profiles * cats));
    let (cat, profile, alive) = (s(cat, pairs), s(profile, classes), s(alive, pairs));
    let (wish, unmet, got) = (s(wish, classes * cats), s(unmet, classes), s(got, classes * cats));
    let (wants, order, units) = (m(wants, pairs * classes), m(order, pairs), m(units, pairs));
    wants.fill(f64::NAN);
    // Score sum per profile and category still on the shelves.
    let mut offers = vec![0.0f64; profiles * cats];
    for k in 0..profiles {
        for p in 0..pairs {
            let value = scores[k * pairs + p];
            if alive[p] != 0 && !value.is_nan() {
                offers[k * cats + cat[p] as usize] += value;
            }
        }
    }
    let mut seen = vec![false; pairs];
    let mut count = 0;
    let mut need = vec![0.0f64; cats];
    for n in 0..classes {
        if unmet[n] <= 0 {
            continue;
        }
        let k = profile[n] as usize;
        let row = &scores[k * pairs..(k + 1) * pairs];
        let (share, offer) = (&shares[k * cats..(k + 1) * cats], &offers[k * cats..(k + 1) * cats]);
        let mut total = 0.0;
        for c in 0..cats {
            let open = wish[n * cats + c] - got[n * cats + c] as f64;
            need[c] = if open > 0.0 { open } else { 0.0 };
            total += need[c];
        }
        if !(total > 0.0) {
            // Only rounding rests are left: follow the usual split.
            need.copy_from_slice(share);
            total = 1.0;
        }
        let (mut gone, mut reach) = (0.0, 0.0);
        for c in 0..cats {
            need[c] = need[c] * unmet[n] as f64 / total;
            if offer[c] > 0.0 {
                reach += share[c];
            } else {
                gone += need[c];
            }
        }
        if switching > 0.0 && gone > 0.0 && reach > 0.0 {
            for c in 0..cats {
                if offer[c] > 0.0 {
                    need[c] += switching * gone * share[c] / reach;
                }
            }
        }
        for p in 0..pairs {
            let c = cat[p] as usize;
            if alive[p] == 0 || row[p].is_nan() || !(offer[c] > 0.0) {
                continue;
            }
            wants[p * classes + n] = need[c] * row[p] / offer[c];
            if !seen[p] {
                seen[p] = true;
                order[count] = p as u32;
                count += 1;
            }
        }
    }
    let items: Vec<(f64, u32)> = order[..count].iter().map(|&p| {
        let mut sum = 0.0;
        for v in &wants[p as usize * classes..(p as usize + 1) * classes] {
            if !v.is_nan() {
                sum += v;
            }
        }
        (sum, p) // pairs are sorted by (store, brand), so the index is the rank of the key
    }).collect();
    let total = py_sum(items.iter().map(|i| i.0)).round_ties_even() as i64;
    let (mut out, mut rank) = (Vec::new(), Vec::new());
    largest_remainder(total, &items, &mut out, &mut rank);
    units[..count].copy_from_slice(&out);
    count
}

/// Give the units on offer per pair to the classes and book them in the class statistics.
/// Same steps as `share_among_classes` in brands.py; `units` returns what found a buyer.
#[no_mangle]
pub unsafe extern "C" fn mk_split(
    pairs: usize, classes: usize, brands: usize, cats: usize, offered: usize,
    index: *const u32, units: *mut i64, wants: *const f64,
    price: *const f64, cat: *const u32, brand: *const u32,
    unmet: *mut i64, bought: *mut i64, spend: *mut f64, cat_units: *mut i64, brand_units: *mut i64,
) {
    let (index, units, wants) = (s(index, offered), m(units, offered), s(wants, pairs * classes));
    let (price, cat, brand) = (s(price, pairs), s(cat, pairs), s(brand, pairs));
    let (unmet, bought, spend) = (m(unmet, classes), m(bought, classes), m(spend, classes));
    let (cat_units, brand_units) = (m(cat_units, classes * cats), m(brand_units, classes * brands));
    let mut credit = vec![0.0f64; classes];
    let mut got = vec![0i64; classes];
    let mut takers: Vec<usize> = Vec::with_capacity(classes);
    for (&p, sold) in index.iter().zip(units.iter_mut()) {
        let p = p as usize;
        let row = &wants[p * classes..(p + 1) * classes];
        let mut total = 0.0;
        takers.clear();
        for (n, &want) in row.iter().enumerate() {
            if !want.is_nan() {
                total += want;
                if want > 0.0 {
                    takers.push(n);
                }
            }
        }
        let scale = *sold as f64 / total;
        let mut left = *sold;
        for &n in &takers {
            credit[n] += row[n] * scale;
            got[n] = 0;
        }
        for &n in &takers {
            let whole = (credit[n].floor() as i64).min(unmet[n]).min(left);
            if whole > 0 {
                got[n] = whole;
                credit[n] -= whole as f64;
                unmet[n] -= whole;
                left -= whole;
            }
        }
        while left > 0 {
            let mut best = usize::MAX;
            for &n in &takers {
                if unmet[n] > 0 && (best == usize::MAX || credit[n] > credit[best]) {
                    best = n;
                }
            }
            if best == usize::MAX {
                break;
            }
            got[best] += 1;
            credit[best] -= 1.0;
            unmet[best] -= 1;
            left -= 1;
        }
        *sold -= left;
        for &n in &takers {
            if got[n] > 0 {
                bought[n] += got[n];
                spend[n] += got[n] as f64 * price[p];
                cat_units[n * cats + cat[p] as usize] += got[n];
                brand_units[n * brands + brand[p] as usize] += got[n];
            }
        }
    }
}
