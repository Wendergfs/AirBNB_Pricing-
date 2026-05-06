export const DEFAULT_COUNTRY = 'United States'
export const DEFAULT_CITY = 'New York'

function marketsFrom(referenceData) {
  return referenceData?.markets || []
}

export function getCountryOptions(referenceData) {
  const countries = new Map()
  marketsFrom(referenceData).forEach((market) => {
    if (!market.country) return
    if (!countries.has(market.country)) {
      countries.set(market.country, {
        label: market.country,
        value: market.country,
      })
    }
  })
  return [...countries.values()].sort((a, b) => a.label.localeCompare(b.label))
}

export function getCityOptions(countryName, referenceData) {
  return marketsFrom(referenceData)
    .filter((market) => !countryName || market.country === countryName)
    .map((market) => ({
      label: market.city,
      value: market.city,
      country: market.country,
    }))
    .sort((a, b) => {
      if (a.country === DEFAULT_COUNTRY && a.value === DEFAULT_CITY) return -1
      if (b.country === DEFAULT_COUNTRY && b.value === DEFAULT_CITY) return 1
      if (a.country === 'Tunisia' && b.country === 'Tunisia') {
        const preferred = ['Tunis', 'La Marsa', 'Hammamet', 'Sousse', 'Djerba Midun', 'Houmt Souk', 'Sfax']
        const aRank = preferred.indexOf(a.value)
        const bRank = preferred.indexOf(b.value)
        if (aRank !== -1 || bRank !== -1) {
          return (aRank === -1 ? 999 : aRank) - (bRank === -1 ? 999 : bRank)
        }
      }
      return a.label.localeCompare(b.label)
    })
}

export function firstCityForCountry(countryName, referenceData) {
  return getCityOptions(countryName, referenceData)[0]?.value || ''
}

export function findMarket(referenceData, cityName, countryName) {
  return marketsFrom(referenceData).find(
    (market) => market.city === cityName && (!countryName || market.country === countryName)
  )
}
