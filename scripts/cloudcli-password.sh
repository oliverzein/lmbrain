#!/usr/bin/env bash
# Usage: ./cloudcli-password.sh <new_password>
# Changes the password for the local CloudCLI user in ~/.cloudcli/auth.db

set -e

DB_PATH="${CLOUDCLI_DB:-$HOME/.cloudcli/auth.db}"
NEW_PASSWORD="$1"

if [ -z "$NEW_PASSWORD" ]; then
  echo "Usage: $0 <new_password>"
  echo "Environment: CLOUDCLI_DB=/path/to/auth.db (optional — defaults to ~/.cloudcli/auth.db)"
  exit 1
fi

if [ ! -f "$DB_PATH" ]; then
  echo "Error: Database not found at $DB_PATH"
  exit 1
fi

# Detect bcrypt — shipped with @siteboon/claude-code-ui
BCRYPT_PATH="$HOME/.npm-global/lib/node_modules/@siteboon/claude-code-ui/node_modules/bcrypt"

if [ ! -d "$BCRYPT_PATH" ]; then
  echo "Error: bcrypt not found at $BCRYPT_PATH. Is CloudCLI installed?"
  exit 1
fi

# Generate bcrypt hash
HASH=$(node -e "
  const bcrypt = require('$BCRYPT_PATH');
  bcrypt.hash('$NEW_PASSWORD', 12).then(h => console.log(h)).catch(e => { console.error(e); process.exit(1); });
")

# Update the database - assumes single user (id=1)
sqlite3 "$DB_PATH" "UPDATE users SET password_hash = '$HASH' WHERE id = 1;"

echo "Password updated successfully for user: $(sqlite3 "$DB_PATH" 'SELECT username FROM users WHERE id = 1;')"
