# Contributing to ScrollCraft

We welcome documentation fixes, reproducible bug reports and code changes. For a bug, [open an issue](https://github.com/mouadhamdouchi/ScrollCraft/issues) with the expected result, what happened and a minimal public example.

## Submit a pull request

ScrollCraft uses the [MIT License](LICENSE). Please contribute only work you have the right to share under these terms. Preserve the [license notices](THIRD_PARTY.md) for third-party code.

1. Fork [ScrollCraft](https://github.com/mouadhamdouchi/ScrollCraft) and clone your fork into a separate development folder. Keep the checkout used for normal updates intact.
2. Start a branch from the latest `main`, for example with `git switch -c docs/first-run`.
3. Make one focused change. For documentation, preview the Markdown and check links and examples. For code, run the relevant tests below.
4. Push the branch to your fork and open a pull request against `mouadhamdouchi/ScrollCraft` on `main`. Describe the change, why it helps and what you tested.

## Testing code changes

1. Work from the Git checkout. Files installed under the Codex skills folder are copies. Run the commands below from your fork. The `-FromCheckout` flag uses your local changes and skips the pull from the official repository.
2. Use a disposable Windows account or temporary installation profile for installer and removal tests. Keep projects, completed videos and working installations outside the test directory.
3. Run the Sunfold preview. Review the state changes, the shot sheet, script and caption timing. For rendering changes run the complete test, then inspect the decoded review sheet and listen to the result.
4. Test both a local static path and a loopback URL when changing capture. Verify that the source tree remains unchanged, including ignored files. Add a small reproduction for a regression.
5. Inspect the staged diff and file list for secrets, user paths, recordings, builds, speech assets and installed software. Share a short sanitized test summary instead of production files.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\update.ps1 -FromCheckout
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tests\demo.ps1 -Preview
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tests\demo.ps1
```

## Dependency and security changes

Pin each dependency and record the source, version and applicable notices. Regenerate lock files for Windows x64 and Python 3.13. Check hashes against trusted release metadata. Keep binary artifacts outside Git. If a change updates a bundled skill, retain its upstream notice and record the new commit in [THIRD_PARTY.md](THIRD_PARTY.md).

Keep websites read-only and treat their contents as untrusted. Test with sample data and a fresh browser profile. Reproduce sensitive issues privately with the maintainer. Never include credentials or private page content in a report.
