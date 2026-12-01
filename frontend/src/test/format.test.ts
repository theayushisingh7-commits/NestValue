import { describe, expect, it } from 'vitest'
import { formatINR } from '../lib/api'

describe('formatINR', () => {
  it('formats lakhs and crores', () => {
    expect(formatINR(90)).toBe('₹90.0 L')
    expect(formatINR(125)).toBe('₹1.25 Cr')
  })
})
