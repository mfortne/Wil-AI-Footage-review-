#!/bin/bash
# ─────────────────────────────────────────────────────────────
#  GitHub Setup — Creates repo and pushes footage pipeline
#  Run this once from inside the footage_pipeline folder
# ─────────────────────────────────────────────────────────────

REPO_NAME="footage-pipeline"
GITHUB_USERNAME=""  # ← PASTE YOUR GITHUB USERNAME HERE

if [ -z "$GITHUB_USERNAME" ]; then
    echo "❌ Set your GITHUB_USERNAME at the top of this script first."
    exit 1
fi

# Check for gh CLI
if ! command -v gh &>/dev/null; then
    echo "❌ GitHub CLI not installed."
    echo "   Run: brew install gh"
    echo "   Then: gh auth login"
    exit 1
fi

echo "🚀 Creating GitHub repo: $REPO_NAME"
gh repo create "$REPO_NAME" --public --description "ARRI/MXF footage proxy creation + Gemini AI tagging pipeline" --confirm 2>/dev/null || \
gh repo create "$REPO_NAME" --public --description "ARRI/MXF footage proxy creation + Gemini AI tagging pipeline"

echo "📁 Initializing git..."
cd "$(dirname "$0")"
git init
git add .
git commit -m "Initial commit: footage pipeline scripts"
git branch -M main
git remote add origin "https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"
git push -u origin main

echo ""
echo "✅ Done! Repo live at: https://github.com/$GITHUB_USERNAME/$REPO_NAME"
