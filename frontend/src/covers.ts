import type { GroupIcon } from './api'

export const groupCovers: Record<GroupIcon, string> = {
  beach: '/covers/beach.svg',
  home: '/covers/home.svg',
  food: '/covers/food.svg',
  road_trip: '/covers/road_trip.svg',
  camping: '/covers/camping.svg',
  city: '/covers/city.svg',
  party: '/covers/party.svg',
  travel: '/covers/travel.svg',
  wedding: '/covers/wedding.svg',
  work: '/covers/work.svg',
  sports: '/covers/sports.svg',
  shopping: '/covers/shopping.svg',
  default: '/covers/default.svg',
}

export const groupCoverNames: Record<GroupIcon, string> = {
  beach: 'Beach & Coastal',
  home: 'Flat & Living',
  food: 'Dining & Cafes',
  road_trip: 'Road Trip & Drive',
  camping: 'Camping & Outdoors',
  city: 'City & Skyline',
  party: 'Party & Celebration',
  travel: 'Flights & Travel',
  wedding: 'Wedding & Gala',
  work: 'Studio & Workspace',
  sports: 'Sports & Fitness',
  shopping: 'Shopping & Gifts',
  default: 'Warm Minimalist Dunes',
}

/**
 * Automatically detects the best suited cover theme based on keywords in the group's name.
 */
export function detectGroupCover(name: string): GroupIcon {
  const text = name.trim().toLowerCase()
  if (!text) return 'default'

  // Beach / Coastal / Island / Pool
  if (/\b(beach|bali|goa|sea|ocean|resort|pool|island|coast|coastal|surf|maldives|phuket|hawaii)\b/i.test(text)) {
    return 'beach'
  }

  // Home / Apartment / Flatmate / Rent
  if (/\b(home|house|flat|apartment|apt|rent|room|roommate|flatmate|stay|groceries|bills|kitchen)\b/i.test(text)) {
    return 'home'
  }

  // Food / Brunch / Dining / Cafe
  if (/\b(food|dinner|lunch|brunch|cafe|restaurant|coffee|drinks|pizza|burger|snack|tasting|dining)\b/i.test(text)) {
    return 'food'
  }

  // Road Trip / Drive / Highway / Cab
  if (/\b(road|trip|drive|cab|car|highway|route|van|convoy|ride)\b/i.test(text)) {
    return 'road_trip'
  }

  // Camping / Mountain / Trekking
  if (/\b(camp|camping|hike|hiking|trek|trekking|mountain|forest|lake|cabin|trail|tent|outdoors)\b/i.test(text)) {
    return 'camping'
  }

  // City / Urban
  if (/\b(city|tokyo|london|york|paris|berlin|skyline|downtown|metro|urban)\b/i.test(text)) {
    return 'city'
  }

  // Party / Festival / Birthday / Night
  if (/\b(party|weekend|night|club|pub|birthday|bday|celebration|fest|festival|drinks|rave)\b/i.test(text)) {
    return 'party'
  }

  // Flights / Vacation / Travel
  if (/\b(travel|tour|flight|vacation|holiday|euro|europe|japan|getaway|abroad)\b/i.test(text)) {
    return 'travel'
  }

  // Wedding / Gala / Ceremony
  if (/\b(wedding|marriage|reception|anniversary|bride|groom|gala)\b/i.test(text)) {
    return 'wedding'
  }

  // Work / Studio / Startup
  if (/\b(work|office|studio|startup|project|client|team|conference|hackathon|biz|business)\b/i.test(text)) {
    return 'work'
  }

  // Sports / Games / Fitness
  if (/\b(sport|sports|football|soccer|cricket|tennis|golf|gym|fitness|match|game|tournament|padel)\b/i.test(text)) {
    return 'sports'
  }

  // Shopping / Market / Thrift
  if (/\b(shop|shopping|market|mall|gifts|haul|thrift|retail)\b/i.test(text)) {
    return 'shopping'
  }

  // Deterministic fallback based on name hash across high quality covers
  const fallbacks: GroupIcon[] = ['beach', 'home', 'travel', 'food', 'road_trip', 'camping', 'city', 'default']
  const hash = [...text].reduce((sum, ch) => sum + ch.charCodeAt(0), 0)
  return fallbacks[hash % fallbacks.length]
}
