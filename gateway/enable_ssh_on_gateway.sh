gateway=$1
password=$2
session=$(curl -H 'Content-Type: application/json' -d "{\"password\": \"$password\"}" --insecure https://$gateway/login | jq -r .session)
curl -X POST -H "X-session: $session" -H 'Content-Type: application/json' -d "{\"key\": \"$(cat ~/.ssh/id_ed25519.pub)\"}" --insecure https://$gateway/ssh_access_credentials
curl -X PUT -H "X-session: $session" -H 'Content-Type: application/json' --insecure https://$gateway/ssh_access
