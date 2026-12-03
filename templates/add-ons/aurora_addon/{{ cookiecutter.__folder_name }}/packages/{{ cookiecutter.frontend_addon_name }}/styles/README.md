# Styles

The styles loader of `@plone/registry` picks up these files and loads them in the app, in the order the add-ons are registered.
Each file is optional: delete the ones your add-on doesn't need.

| File | Loaded in | Cascade layer | Use it for |
|---|---|---|---|
| `tokens.css` | The Public UI and the CMSUI editor | `theme`, set by the loader | The values of the design tokens, such as colors, fonts and spacing |
| `content.css` | The Public UI and the CMSUI editor | `plone-content`, set by the loader | The styles of blocks |
| `publicui.css` | The Public UI | Declare your own, usually `custom` | The page frame and the add-on's Public UI components |
| `cmsui.css` | The CMSUI | Declare your own, usually `custom` | The add-on's own CMSUI components |

Each file explains its rules in its opening comment.

## Documentation

- [Theming in Plone Aurora](https://plone-aurora.readthedocs.io/conceptual-guides/theming.html): how themes, tokens and cascade layers work together.
- [Add-ons styles loader](https://plone-aurora.readthedocs.io/conceptual-guides/add-on-styles-loader.html): how the app loads these files, and the authoring rules.
- [Theme tokens](https://plone-aurora.readthedocs.io/reference/theme-tokens.html): every token, its default, and what it drives.
- [Style blocks in a theme](https://plone-aurora.readthedocs.io/how-to-guides/style-blocks-in-a-theme.html): every block's classnames and tokens.
- [Create a theme on top of Agave](https://plone-aurora.readthedocs.io/how-to-guides/create-a-theme-on-top-of-agave.html): change Agave's look and add skins.
- [Create a theme that replaces Agave](https://plone-aurora.readthedocs.io/how-to-guides/create-a-theme-that-replaces-agave.html): a theme of your own, with or without Tailwind CSS.
