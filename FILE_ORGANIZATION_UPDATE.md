# File Organization Update - Summary

## 📋 Changes Made

The file organization has been updated according to the user's requirements. Articles are now created in separate subfolders named by the article title, with media attachments stored in an "attachments" subfolder.

## 🗂️ New File Structure

### Before (Old Structure)
```
converted/
├── 948510_article-title.md
├── 948510_article-title_assets/
│   ├── image1.jpg
│   └── video1.mp4
└── 123456_another-article.md
```

### After (New Structure)
```
converted/
├── 948510_Test-Article-Title/
│   ├── 948510_Test-Article-Title.md
│   └── attachments/
│       ├── image1_a1b2c3d4.jpg
│       └── video1_i9j0k1l2.mp4
├── 123456_Another-Article/
│   ├── 123456_Another-Article.md
│   └── attachments/
│       └── diagram_m3n4o5p6.svg
└── batch-report.json
```

## 🔧 Technical Changes

### 1. Asset Downloader (`asset_downloader.py`)
- **Updated `download_assets` method**: Now takes `article_dir` instead of `output_dir` and `article_id`
- **Changed assets directory**: Creates `attachments/` folder within article directory
- **Updated asset references**: Assets now referenced as `attachments/filename.ext`
- **Simplified filename generation**: Removed article_id parameter from filename generation

### 2. Main Converter (`converter.py`)
- **Added `_generate_safe_directory_name` method**: Creates safe directory names from article titles
- **Updated article creation flow**: Creates article directory first, then saves files within it
- **Modified all output paths**: All formats (Markdown, HTML, text) now save to article subdirectory
- **Updated asset directory references**: Points to `attachments/` subfolder

### 3. Batch Command (`batch.py`)
- **Updated existing article detection**: Now checks for directory existence instead of file existence
- **Improved skip logic**: Looks for directories matching `{article_id}_*` pattern

### 4. Validate Command (`validate.py`)
- **Enhanced article discovery**: Searches for articles in subdirectories as well as root directory
- **Updated asset validation**: Handles new `attachments/` path structure
- **Backward compatibility**: Still supports old file structure for validation

### 5. Documentation Updates
- **Updated README.md**: Reflects new file organization structure
- **Updated example references**: Asset paths now use `attachments/` prefix
- **Updated test expectations**: Integration tests verify new directory structure

## ✅ Key Features

### Directory Naming
- **Format**: `{article_id}_{safe_title}/`
- **Safe title generation**: Removes special characters, converts spaces to dashes
- **Length limitation**: Titles truncated to 60 characters for directory names
- **Uniqueness**: Article ID prefix ensures unique directories

### Asset Organization
- **Dedicated folder**: All assets in `attachments/` subfolder
- **Clean references**: Markdown links use `attachments/filename.ext` format
- **Consistent structure**: Every article has its own self-contained directory

### Backward Compatibility
- **Validation support**: Can validate both old and new file structures
- **Migration friendly**: Existing installations can coexist with new structure

## 🧪 Testing Results

```bash
Generated directory name: 123456_Test-Article-Advanced-Python-Tips-Tricks
Generated filename: 123456_Test-Article-Advanced-Python-Tips-Tricks.md
Directory and filename generation working correctly! ✓
```

## 📝 Usage Examples

### Convert Single Article (New Structure)
```bash
habr-converter convert https://habr.com/ru/articles/948510/
```

**Output:**
```
converted/
└── 948510_Article-Title/
    ├── 948510_Article-Title.md
    └── attachments/
        ├── image1_hash.jpg
        └── image2_hash.png
```

### Batch Convert (New Structure)
```bash
habr-converter batch urls.txt --output-dir ./my-articles
```

**Output:**
```
my-articles/
├── 948510_First-Article/
│   ├── 948510_First-Article.md
│   └── attachments/
├── 123456_Second-Article/
│   ├── 123456_Second-Article.md
│   └── attachments/
└── batch-report.json
```

### Validate Articles (Supports Both Structures)
```bash
habr-converter validate ./converted
```

**Features:**
- Detects articles in subdirectories (new structure)
- Also checks root directory (old structure)
- Validates asset paths for both `attachments/` and old asset folder formats

## 🔄 Migration Notes

### For Existing Users
- **No breaking changes**: Old structure files can still be validated
- **New conversions**: Will use new directory structure automatically
- **Mixed environments**: Both structures can coexist in same output directory

### For Developers
- **API changes**: `download_assets` method signature updated
- **Path handling**: Asset references now relative to article directory
- **Testing updates**: Integration tests updated for new structure

## ✨ Benefits

1. **Better Organization**: Each article is self-contained in its own folder
2. **Cleaner Asset Management**: All assets in dedicated `attachments/` folder
3. **Improved Portability**: Articles can be easily moved/shared as complete units
4. **Clearer Structure**: Directory names clearly identify articles
5. **Scalable**: Better handling of large numbers of converted articles

The updated file organization provides a much cleaner and more organized structure for converted Habr articles, making them easier to manage and share while maintaining full functionality of the conversion tool.