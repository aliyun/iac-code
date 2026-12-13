# 加速区域与可选能力

产品入口见[全站加速 DCDN](knowledge://clouds/aliyun/products/dcdn/dcdn.md)。本页说明加速区域选择与资源组、标签、顶级域名的启用条件；属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)。

## 选择加速区域

- `Scope` 可选，官方取值为 `domestic`（仅中国内地）、`overseas`（全球，不包含中国内地）、`global`（全球），默认 `domestic`。面向中国内地业务保持默认即可；需要海外或全球加速时在创建前确定，`Scope` 创建后不可栈内更新。
- 官方文档注明该设置存在适用账号与区域限制，启用 `overseas` 或 `global` 前核对官方文档确认账号可用。
- 调用方明确指定加速区域时，即使等于默认值 `domestic` 也显式写入 `Scope`；未指定时不必主动补写默认值。

## 归组与打标

- 需要把域名归入特定资源组管理时，显式指定 `ResourceGroupId` 为已有资源组 ID；留空时系统自动填入默认资源组 ID。
- 需要分类标记时配置 `Tags`，创建时最多 20 个。每项含 `Key`（必填）与 `Value`（可选），长度均不超过 128 个字符；完整路径为 `Properties.Tags[*].Key` 与 `Properties.Tags[*].Value`，是列表项字段而非资源一级属性。

## 受限能力与易错边界

- `TopLevelDomain` 可选，仅白名单用户可配置，普通账号不要写入。
- 未确认账号适用就启用非默认 `Scope`，或普通账号写入 `TopLevelDomain`，配置无法按预期生效；启用前先核对适用条件。
- 调用方未要求时主动补写 `Scope: domestic`、`ResourceGroupId` 等可选默认值会扩大变更面；按需显式配置即可。
- 入栈后修改 `Scope` 或既有标签项的 `Key`/`Value`：官方标注不允许更新（`Tags` 仅列表整体允许更新）；变更路径与替换风险见[配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dcdn/config-migration.md)。
