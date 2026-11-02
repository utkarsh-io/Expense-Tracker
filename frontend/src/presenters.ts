import type { ExpenseCategory, GroupIcon } from './api'

export const groupIcons: Record<GroupIcon, string> = {
  default: '👥', beach: '🏖️', city: '🌇', camping: '🏕️', home: '🏠', party: '🎉', food: '🍜', travel: '✈️', road_trip: '🚙', wedding: '💍', work: '💼', sports: '⚽', shopping: '🛍️',
}

export const groupColors: Record<GroupIcon, string> = {
  default: '#dce0ff', beach: '#ffe3b5', city: '#f0d5ff', camping: '#d7f5df', home: '#d7e8ff', party: '#ffd5df', food: '#ffe5c7', travel: '#d8ecff', road_trip: '#d8f1e9', wedding: '#f5d9e8', work: '#dce2ed', sports: '#dcf2d3', shopping: '#ecd9ff',
}

export const categoryIcons: Record<ExpenseCategory, string> = {
  other: '🧾', food: '🍽️', groceries: '🧺', transport: '🚙', accommodation: '🏨', entertainment: '🎬', shopping: '🛍️', health: '❤️', bills: '📄', education: '🎓', gifts: '🎁', sports: '🏅', travel: '✈️',
}

export const categoryBgColors: Record<ExpenseCategory, string> = {
  food: '#FDECEE',
  groceries: '#EAF6EE',
  transport: '#EBF3FC',
  accommodation: '#FBF1E6',
  entertainment: '#F4EBFD',
  shopping: '#FDF0E6',
  other: '#F2ECE3',
  health: '#FDECEE',
  bills: '#FAF2E6',
  education: '#EAF6EE',
  gifts: '#FDECF4',
  sports: '#EAF6EE',
  travel: '#EBF3FC',
}

export const formatMoney = (
  amountMinor: number,
  currencyCode = 'INR',
  withSign = false,
  forceDecimals = false,
) => {
  const sign = withSign && amountMinor > 0 ? '+' : ''
  const locale = currencyCode === 'INR' ? 'en-IN' : 'en-GB'
  const minDecimals = forceDecimals ? 2 : (amountMinor % 100 === 0 ? 0 : 2)
  return `${sign}${new Intl.NumberFormat(locale, {
    style: 'currency',
    currency: currencyCode,
    minimumFractionDigits: minDecimals,
    maximumFractionDigits: 2,
  }).format(amountMinor / 100)}`
}

export const formatDate = (value: string) =>
  new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'long', year: 'numeric' }).format(
    new Date(`${value}T00:00:00`),
  )

export const colorForId = (id: string) => {
  const palette = ['#6e7bff', '#f2a65a', '#52c7a5', '#ec6f86', '#8a72d6', '#4ea7d8']
  return palette[
    [...id].reduce((sum, character) => sum + character.charCodeAt(0), 0) % palette.length
  ]
}
