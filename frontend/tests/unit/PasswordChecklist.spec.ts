import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import PasswordChecklist from '@/shared/ui/PasswordChecklist.vue'

describe('PasswordChecklist', () => {
  it('shows progress and marks satisfied requirements', async () => {
    const wrapper = mount(PasswordChecklist, {
      props: { password: 'Travel2026!' },
      global: { stubs: { UIcon: true } },
    })

    expect(wrapper.text()).toContain('4 / 4')
    expect(wrapper.findAll('li')).toHaveLength(4)
    expect(wrapper.findAll('li').every((item) => item.classes().includes('text-success'))).toBe(
      true,
    )

    await wrapper.setProps({ password: 'travel' })
    expect(wrapper.text()).toContain('0 / 4')
    expect(wrapper.findAll('li').every((item) => item.classes().includes('text-muted'))).toBe(true)
  })
})
