import { t } from "../i18n.js?v=web-repl-ui-277";

const SOURCE_LABELS = {
  External: t("External command"), AK: t("AccessKey"), StsToken: t("STS Token"),
  OAuth: t("OAuth browser login"), EcsRamRole: t("ECS RAM Role"), RamRoleArn: t("RAM role"),
};

export function createRoleChainEditor(api, helpers, context) {
  const { makeElement, makeField, makeTextInput, makePasswordInput, withPasswordToggle, makeNumberInput,
    makeSelect, appendOption, makeButton, formatLocalEpoch } = helpers;
  const element = makeElement("div", { className: "workspace-cloud-role-chain" });
  const sourceSection = makeElement("section", { className: "workspace-cloud-chain-section" });
  const targetSection = makeElement("section", { className: "workspace-cloud-chain-section" });
  const sourceMode = makeSelect("workspace-chain-source-mode");
  for (const [mode, label] of Object.entries(SOURCE_LABELS)) appendOption(sourceMode, mode, label);
  sourceMode.value = "External";
  const sourceFields = makeElement("div", { className: "workspace-cloud-chain-source-fields" });
  const input = (name, placeholder = "") => makeTextInput(`workspace-chain-${name}`, placeholder);
  const command = input("command", "credential-helper");
  const ttl = makeNumberInput("workspace-chain-source-ttl", "3600");
  const ak = input("access-key-id", "AccessKeyId");
  const secret = makePasswordInput("workspace-chain-secret", "AccessKeySecret");
  const token = makePasswordInput("workspace-chain-token", t("STS token"));
  const secretField = withPasswordToggle(secret, { confirm: context.confirmSecretReveal, kind: "aliyun",
    id: "chain-source-secret", fieldLabel: t("AccessKeySecret") });
  const tokenField = withPasswordToggle(token, { confirm: context.confirmSecretReveal, kind: "aliyun",
    id: "chain-source-token", fieldLabel: t("Temporary security token") });
  const sourceArn = input("source-role-arn", "acs:ram::123:role/source-role");
  const sourceSession = input("source-session", "iac-code-source");
  const ecsRole = input("ecs-role", t("ECS RAM Role Name"));
  const site = makeSelect("workspace-chain-oauth-site");
  appendOption(site, "CN", t("China (aliyun.com)"));
  appendOption(site, "INTL", t("International (alibabacloud.com)"));
  site.value = "CN";
  const login = makeButton(t("Log in with browser"), "workspace-chain-oauth-login", "workspace-action workspace-action-primary");
  const cancelLogin = makeButton(t("Cancel"), "workspace-chain-oauth-cancel");
  cancelLogin.hidden = true;
  const loginStatus = makeElement("p", { className: "workspace-cloud-external-status" });
  const roleArn = input("role-arn", "acs:ram::123:role/target-role");
  const sessionName = input("session-name", "iac-code");
  const expiry = makeElement("span", { className: "workspace-field-value" });
  const ttlHint = makeElement("span", { className: "workspace-field-hint" });
  const sourceExpiry = makeElement("span", { className: "workspace-field-value" });
  const preview = makeElement("p", { className: "workspace-cloud-chain-preview" });
  const validate = makeButton(t("Validate credential chain"), "workspace-chain-validate", "workspace-action workspace-action-primary");
  const status = makeElement("p", { className: "workspace-cloud-external-status", attributes: { role: "status", "aria-live": "polite" } });
  let validated = false, generation = 0, ttlManual = false, cache = null, savedSource = null, oauth = null;
  let loginController = null;
  let configuredStsRegion = "";
  let configuredSessionDuration = 3600;

  const update = () => {
    preview.textContent = `${SOURCE_LABELS[sourceMode.value]} → ${t("Target role")} → STS`;
    expiry.textContent = formatLocalEpoch(cache?.expiration) || t("Not validated");
    sourceExpiry.textContent = formatLocalEpoch(cache?.sourceCache?.credentialExpiration) || t("Not provided");
    ttlHint.textContent = ttlManual ? t("Custom TTL; limited by credential expiry.")
      : cache?.sourceCache?.credentialExpiration ? t("Detected from credential expiry (with a 60-second margin).")
      : cache?.sourceCache?.cached ? t("No expiry provided; defaults to 3600 seconds.")
      : t("Filled after validation; you can edit it.");
    context.onStateChange();
  };
  const invalidate = () => {
    generation++;
    validated = false;
    cache = null;
    status.textContent = t("Not validated");
    update();
  };
  const fillSource = (value) => {
    const source = value?.mode === sourceMode.value ? value : {};
    command.value = source.processCommand || "";
    ttlManual = source.externalCacheTtl != null;
    ttl.value = String(source.externalCacheTtl ?? source.externalCache?.suggestedTtl ?? "");
    ak.value = source.accessKeyId || "";
    secret.value = source.accessKeySecret || "";
    token.value = source.stsToken || "";
    sourceArn.value = source.ramRoleArn || "";
    sourceSession.value = source.ramSessionName || "";
    ecsRole.value = source.ramRoleName || "";
    site.value = source.oauthSiteType || "CN";
    oauth = source.mode === "OAuth" && source.configured ? source : null;
    loginStatus.textContent = oauth ? t("Login succeeded.") : "";
    secretField.conceal(); tokenField.conceal();
  };
  const renderSource = () => {
    const rows = [];
    const mode = sourceMode.value;
    if (["AK", "StsToken", "RamRoleArn"].includes(mode)) {
      rows.push(makeField(t("AccessKeyId"), ak), makeField(t("AccessKeySecret"), secretField.wrap));
    }
    if (mode === "StsToken") rows.push(makeField(t("StsToken"), tokenField.wrap));
    if (mode === "RamRoleArn") {
      rows.push(makeField(t("RamRoleArn"), sourceArn), makeField(t("RamSessionName"), sourceSession));
    }
    if (mode === "External") {
      const commandField = makeField(t("External command"), command, t("Command that returns AK or StsToken credentials as JSON."));
      commandField.className += " workspace-cloud-command-field";
      const ttlField = makeField(t("Cache TTL (seconds)"), ttl, t("Credentials stay in memory; expiry limits the cache lifetime."));
      ttlField.children[0].append(ttlHint);
      rows.push(commandField, ttlField, makeField(t("Credential expiry"), sourceExpiry));
    }
    if (mode === "EcsRamRole") rows.push(makeField(t("ECS RAM Role Name"), ecsRole, t("Leave blank to auto-detect from ECS metadata")));
    if (mode === "OAuth") {
      const row = makeElement("div", { className: "workspace-cloud-command-control workspace-cloud-chain-login" });
      const buttons = makeElement("div", { className: "workspace-cloud-command-input" });
      buttons.append(login, cancelLogin);
      row.append(buttons, loginStatus);
      rows.push(makeField(t("Login site"), site), row);
    }
    sourceFields.replaceChildren(...rows);
    update();
  };
  const heading = label => makeElement("h4", { className: "workspace-cloud-chain-heading", textContent: label });
  sourceSection.append(heading(t("Source credentials")), makeField(t("Credential type"), sourceMode), sourceFields);
  const targetArnField = makeField(t("RAM role ARN"), roleArn, t("The RAM role ARN to assume"));
  targetArnField.className += " workspace-cloud-command-field";
  targetSection.append(heading(t("Target role")), targetArnField,
    makeField(t("Session name"), sessionName),
    makeField(t("Credential expiry"), expiry));
  const validationRow = makeElement("div", { className: "workspace-cloud-command-control workspace-cloud-chain-validation" });
  const validationButtons = makeElement("div", { className: "workspace-cloud-command-input" });
  validationButtons.append(validate);
  validationRow.append(status, validationButtons);
  element.append(preview, sourceSection, targetSection);

  const payload = region => {
    const mode = sourceMode.value;
    let source = { mode };
    if (["AK", "StsToken", "RamRoleArn"].includes(mode)) Object.assign(source, { accessKeyId: ak.value.trim(), accessKeySecret: secret.value });
    if (mode === "StsToken") source.stsToken = token.value;
    if (mode === "RamRoleArn") Object.assign(source, { ramRoleArn: sourceArn.value.trim(), ramSessionName: sourceSession.value.trim() });
    if (mode === "External") {
      const value = Number(ttl.value);
      if (ttlManual && (!Number.isInteger(value) || value < 1)) throw new Error(t("Cache TTL must be a positive number of seconds."));
      Object.assign(source, { processCommand: command.value.trim(), externalCacheTtl: ttlManual ? value : null });
    }
    if (mode === "EcsRamRole") source.ramRoleName = ecsRole.value.trim();
    if (mode === "OAuth") source = { mode, oauthSiteType: site.value, oauthSessionId: oauth?.oauthSessionId || "",
      ...(oauth?.useSavedOAuth ? { useSavedOAuth: true } : {}) };
    return { mode: "ChainableRamRoleArn", region, source, ramRoleArn: roleArn.value.trim(),
      ramSessionName: sessionName.value.trim(), expiredSeconds: configuredSessionDuration, stsRegion: configuredStsRegion };
  };
  for (const field of [command, ak, secret, token, sourceArn, sourceSession, ecsRole, roleArn, sessionName]) {
    field.addEventListener("input", invalidate);
  }
  ttl.addEventListener("input", () => { ttlManual = Boolean(ttl.value.trim()); update(); });
  site.addEventListener("change", () => { oauth = null; loginStatus.textContent = ""; invalidate(); });
  sourceMode.addEventListener("change", () => {
    loginController?.abort(); loginController = null;
    login.disabled = false; cancelLogin.hidden = true;
    fillSource(savedSource); invalidate(); renderSource();
  });
  validate.addEventListener("click", async () => {
    invalidate();
    const current = generation;
    validate.disabled = true;
    status.textContent = t("Validating credential chain…");
    try {
      const response = await api.validateAliyunRoleChain(payload(context.getRegion()));
      if (current !== generation) return;
      cache = response.roleChain;
      validated = Boolean(cache?.cached);
      if (!ttlManual && cache?.sourceCache) ttl.value = String(cache.sourceCache.suggestedTtl);
      status.textContent = t("Credential chain validated.");
      update();
    } catch (error) {
      if (current !== generation) return;
      status.textContent = error instanceof Error ? error.message : String(error);
    } finally {
      validate.disabled = false;
    }
  });
  login.addEventListener("click", async () => {
    const controller = new AbortController();
    loginController = controller;
    invalidate();
    login.disabled = true; cancelLogin.hidden = false;
    loginStatus.textContent = t("Opening the browser; please complete login on the Alibaba Cloud page… (if the browser did not open or was closed, click Cancel)");
    try {
      const response = await api.oauthLoginAliyun({ site: site.value, region: context.getRegion(), sourceOnly: true, signal: controller.signal });
      if (loginController !== controller || sourceMode.value !== "OAuth") return;
      oauth = response;
      loginStatus.textContent = t("Login succeeded.");
    } catch (error) {
      if (loginController !== controller || sourceMode.value !== "OAuth") return;
      loginStatus.textContent = error?.name === "AbortError" ? t("OAuth login cancelled.") : String(error.message || error);
    } finally {
      if (loginController === controller) { loginController = null; login.disabled = false; cancelLogin.hidden = true; }
    }
  });
  cancelLogin.addEventListener("click", () => { loginController?.abort(); });
  return {
    element, validationElement: validationRow, payload, invalidate,
    isValidated: () => validated,
    cancel() { generation++; loginController?.abort(); loginController = null; login.disabled = false; cancelLogin.hidden = true; },
    load(summary, fallback) {
      generation++;
      savedSource = summary?.source || (fallback?.mode === "OAuth" ? { ...fallback, useSavedOAuth: true } : fallback);
      sourceMode.value = SOURCE_LABELS[savedSource?.mode] ? savedSource.mode : "External";
      roleArn.value = summary?.ramRoleArn || "";
      sessionName.value = summary?.ramSessionName || "iac-code";
      configuredSessionDuration = summary?.expiredSeconds ?? 3600;
      configuredStsRegion = summary?.stsRegion || "";
      fillSource(savedSource);
      cache = summary?.roleChain || null;
      validated = Boolean(cache?.cached);
      status.textContent = validated ? t("Credential chain validated.") : t("Not validated");
      renderSource();
    },
  };
}
