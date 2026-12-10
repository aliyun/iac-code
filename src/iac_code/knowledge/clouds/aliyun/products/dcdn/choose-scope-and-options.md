# 选择加速区域与可选能力

何时采用：决定 `ALIYUN::DCDN::Domain` 的加速范围，以及健康检查、标签、资源组、顶级域名等可选属性是否显式配置。产品用途与必填约束见[全站加速 DCDN 主入口](knowledge://clouds/aliyun/products/dcdn/dcdn.md)；域名与回源的必填配置见[接入加速域名与配置回源](knowledge://clouds/aliyun/products/dcdn/add-accelerated-domain.md)。

## 加速区域 Scope

- 官方 schema 的 `AllowedValues` 为 `domestic`、`overseas`、`global`，默认 `domestic`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)）。
- 官方文档对该设置附有账号适用条件，提供的摘录不完整（仅可见与中国内地以外用户相关的片段）。启用 `overseas`/`global` 前先到[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)或控制台核对完整限制，确认当前账号可用；不要凭枚举值直接推断可用性，也不在模板中推断缺失细节。
- 操作判断：仅服务中国内地用户时保持默认；业务覆盖中国内地以外用户时再评估非默认区域并核对资格。业务未明确要求区域时不主动写入 `Scope`；业务以文字明确指定某区域时显式写入对应取值（即使与默认一致），让模板自描述、避免歧义。

## 健康检查 CheckUrl

- 可选，string，回源健康检查 URL（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)）。需要 DCDN 对源站做健康检查时设置；探测行为与 URL 格式约束未被摘录覆盖，配置前查官方文档，不凭经验填写。

## 标签 Tags

- 可选，list，创建时最多 20 个（schema 约束 `Length.Max = 20`）；每项含 `Key` 与 `Value` 两个字段，必填性与取值约束在摘录中不完整，以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)或 `GetResourceType` 为准。
- 操作判断：需要分账、检索或自动化运维时再打标签，规划标签体系时为 20 个上限预留余量。属性路径是 `Properties.Tags[*].Key` / `Properties.Tags[*].Value`，注意区分列表项字段与资源一级属性。

## 资源组 ResourceGroupId

- 可选，string；留空时系统自动填入默认资源组 ID（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)）。
- 操作判断：需要按项目/部门把域名归入特定资源组做权限或财务管理时，显式指定已有资源组 ID；否则不必写入，交给默认行为。
- 排查归属时注意：留空不等于没有资源组，系统已自动填入默认资源组 ID。

## 顶级域名 TopLevelDomain

- 可选，string，仅白名单用户可配置（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)）。普通账号不要写入；确有需求先向阿里云确认白名单资格，再在模板中启用。

## 容易踩的坑

- 把默认 `domestic` 可用误推为所有账号都能用 `overseas`/`global`，或普通账号写入 `TopLevelDomain`；这类账号/白名单门槛离线结构校验发现不了，启用前核对官方完整说明。
- 未要求时补齐可选默认值（如 `Scope: domestic`、`ResourceGroupId`），会引入用户未要求的配置变更。
- `Tags` 超过 20 个，或把标签项写成资源一级属性；超限会在模板校验或创建时失败。
