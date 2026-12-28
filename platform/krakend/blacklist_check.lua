function check_blacklist()
  local request = ctx.load()
  local token = nil

  local authorization = request:headers("Authorization")
  if authorization and authorization ~= "" then
    token = string.match(authorization, "^[Bb]earer%s+(.+)$")
  end

  if not token or token == "" then
    local cookie = request:headers("Cookie")
    if cookie and cookie ~= "" then
      token = string.match(cookie, "access_token=([^;]+)")
    end
  end

  if not token or token == "" then
    return
  end

  local body = '{"token":"' .. token .. '"}'
  local response = http_response.new(
    "http://user-service:8001/api/v1/users/internal/blacklist-check",
    "POST",
    body,
    { ["Content-Type"] = "application/json" }
  )
  local status = response:statusCode()
  local response_body = response:body()
  response:close()

  if status ~= 200 then
    custom_error("Authorization service unavailable", 503, "application/json")
  end

  if string.find(response_body, '"blacklisted":true', 1, true) then
    custom_error("Token revoked", 401, "application/json")
  end
end
