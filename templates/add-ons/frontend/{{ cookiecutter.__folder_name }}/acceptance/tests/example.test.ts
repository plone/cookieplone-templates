import { createContent } from '@plone/volto/acceptance/tests/content';
import { login } from '@plone/volto/acceptance/tests/login';
import { expect, test } from '@plone/volto/acceptance/tests/test';

test.describe('Example acceptance tests', () => {
  test.beforeEach(async ({ page }) => {
    // Given a logged in editor, and a page
    await createContent(page, {
      contentType: 'Document',
      contentId: 'document',
      contentTitle: 'Test document',
    });
    await login(page);
  });

  test('As an editor, I can edit a page', async ({ page }) => {
    await page.goto('/document/edit');
    await page.locator('#toolbar-save').click();

    await expect(page).toHaveURL(/\/document$/);
    await expect(
      page.getByRole('heading', { name: 'Test document' }),
    ).toBeVisible();
  });
});
