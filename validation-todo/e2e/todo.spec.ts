import { test, expect } from '@playwright/test';

test('full user journey', async ({ page }) => {
  await page.goto('/');

  // Empty state shown
  await expect(page.getByText('暂无待办事项')).toBeVisible();

  // Create a todo
  const input = page.getByPlaceholder('接下来要做什么？');
  await input.fill('买菜');
  await page.getByRole('button', { name: /添加/i }).click();
  await expect(page.getByText('买菜')).toBeVisible();
  await expect(page.getByText('1 项待完成')).toBeVisible();

  // Create second todo
  await input.fill('遛狗');
  await page.getByRole('button', { name: /添加/i }).click();
  await expect(page.getByText('遛狗')).toBeVisible();
  await expect(page.getByText('2 项待完成')).toBeVisible();

  // Toggle first todo
  const firstCheckbox = page.locator('input[type="checkbox"]').first();
  await firstCheckbox.click();
  await expect(page.getByText('1 项待完成')).toBeVisible();

  // Filter active
  await page.getByText('进行中').click();
  await expect(page.getByText('遛狗')).toBeVisible();
  await expect(page.getByText('买菜')).not.toBeVisible();

  // Filter completed
  await page.getByText('已完成').click();
  await expect(page.getByText('买菜')).toBeVisible();
  await expect(page.getByText('遛狗')).not.toBeVisible();

  // Filter all
  await page.getByText('全部').click();
  await expect(page.getByText('遛狗')).toBeVisible();

  // Delete first todo
  const deleteBtn = page.getByText('删除').first();
  await deleteBtn.click();
  await expect(page.getByText('买菜')).not.toBeVisible();
  await expect(page.getByText('1 项待完成')).toBeVisible();

  // Empty state when filtering completed with none
  await page.getByText('已完成').click();
  await expect(page.getByText('暂无待办事项')).toBeVisible();
});