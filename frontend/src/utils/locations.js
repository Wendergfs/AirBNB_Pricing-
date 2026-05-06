import { City, Country } from 'country-state-city'

export const DEFAULT_COUNTRY = 'United States'
export const DEFAULT_CITY = 'New York'

const cityPriority = {
  Tunisia: ['Tunis', 'La Marsa', 'Sidi Bou Said', 'Carthage', 'Hammamet', 'Sousse', 'Monastir', 'Mahdia', 'Djerba Midun', 'Houmt Souk', 'Sfax', 'Nabeul', 'Bizerte', 'Tozeur'],
  'United States': ['New York', 'Los Angeles', 'Miami', 'San Francisco', 'Chicago', 'Austin', 'Seattle', 'Boston'],
  France: ['Paris', 'Nice', 'Lyon', 'Marseille', 'Bordeaux'],
  Spain: ['Barcelona', 'Madrid', 'Valencia', 'Seville', 'Malaga'],
  'United Kingdom': ['London', 'Edinburgh', 'Manchester', 'Liverpool'],
  'United Arab Emirates': ['Dubai', 'Abu Dhabi', 'Sharjah'],
}

const countries = Country.getAllCountries()

export function getCountryOptions() {
  return countries
    .map((country) => ({
      label: country.name,
      value: country.name,
      isoCode: country.isoCode,
      currency: country.currency,
    }))
    .sort((a, b) => a.label.localeCompare(b.label))
}

export function getCountryCode(countryName) {
  return countries.find((country) => country.name === countryName)?.isoCode
}

export function getCityOptions(countryName) {
  const countryCode = getCountryCode(countryName)
  if (!countryCode) return []

  const seen = new Set()
  const priority = cityPriority[countryName] || []
  const options = City.getCitiesOfCountry(countryCode)
    .filter((city) => {
      const key = city.name.toLowerCase()
      if (seen.has(key)) return false
      seen.add(key)
      return true
    })
    .map((city) => ({
      label: city.name,
      value: city.name,
      country: countryName,
      latitude: city.latitude ? Number(city.latitude) : null,
      longitude: city.longitude ? Number(city.longitude) : null,
    }))

  priority.forEach((cityName) => {
    const key = cityName.toLowerCase()
    if (!seen.has(key)) {
      seen.add(key)
      options.push({ label: cityName, value: cityName, country: countryName, latitude: null, longitude: null })
    }
  })

  return options.sort((a, b) => {
    const aRank = priority.indexOf(a.value)
    const bRank = priority.indexOf(b.value)
    if (aRank !== -1 || bRank !== -1) {
      return (aRank === -1 ? 999 : aRank) - (bRank === -1 ? 999 : bRank)
    }
    return a.label.localeCompare(b.label)
  })
}

export function firstCityForCountry(countryName) {
  return getCityOptions(countryName)[0]?.value || ''
}

export function resolveCountryForCity(cityName, fallbackCountry = DEFAULT_COUNTRY) {
  if (!cityName) return fallbackCountry
  for (const country of countries) {
    const match = City.getCitiesOfCountry(country.isoCode)?.some((city) => city.name === cityName)
    if (match) return country.name
  }
  return fallbackCountry
}
