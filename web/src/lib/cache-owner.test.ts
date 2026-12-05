import { describe, expect, it } from 'vitest'

import { cacheOwnerChanged } from './cache-owner'

describe('cacheOwnerChanged', () => {
  it('is false for the same login', () => {
    expect(cacheOwnerChanged('zach', 'zach')).toBe(false)
  })

  it('is true when a different login signs in', () => {
    expect(cacheOwnerChanged('zach', 'alex')).toBe(true)
  })

  it('is false the first time a login is seen (nothing recorded yet)', () => {
    expect(cacheOwnerChanged(null, 'zach')).toBe(false)
  })
})
