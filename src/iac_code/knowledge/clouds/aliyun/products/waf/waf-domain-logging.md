# 按域名开启 WAF 日志采集

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于使用 `ALIYUN::WAF::LogServiceEnable`，为已添加到 WAF 的指定域名开启日志采集，以支持审计与攻击排查；换实例迁移时按「换实例迁移：切换顺序与旧配置处置」决定改指与移除时机。资源用途、属性、更新约束和输出依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)。

## 采用条件与资源依赖

- 该资源由栈执行“开启指定域名日志采集”的配置动作，不是只读查询，也不负责购买实例或接入域名。只查询实例或域名信息时，不要为了读取数据而声明它。
- 已购 WAF 实例、目标域名已添加到该实例是前置条件。`InstanceId`（String，必填）可用 `DescribeInstanceInfo` 查询核实；该 API 只确认输入，不能替代 ROS 的开启动作。`Domain`（String，必填）必须填该实例侧已添加的域名名称，取得实例 ID 或通过参数校验都不会自动满足此前提。
- 复用已有实例时，由既有实例的实例 ID 标识目标；同栈新建 WAF3 实例时，可从实例资源实际支持的 `InstanceId` 输出引用，并建立所需创建依赖。不要填实例名称或资源逻辑 ID。若同栈还负责域名接入，必须先保证域名接入完成，再执行本资源；仅声明顺序或引用实例 ID，不能证明域名已添加。
- 两项属性的“允许更新”均为**否**。更新既有模板时仍需保留两项必填属性；需要更换实例或域名时，改值不是受支持的原地更新，先按官方资源文档或 ROS `GetResourceType` 核对栈变更与替换影响，切换与移除顺序见下文「换实例迁移：切换顺序与旧配置处置」。

新建实例的选型见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)，存量旧版实例维护见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。

## 换实例迁移：切换顺序与旧配置处置

适用于旧版升级到 WAF 3.0、WAF 3.0 计费迁移释放重建等导致 `InstanceId` 变化的场景：模板已有本资源，需要决定何时把采集指向新实例、何时移除旧配置，避免审计断档。本节只处理采集配置自身；实例迁移总体顺序见[WAF 3.0 实例计费迁移与存量保护](knowledge://clouds/aliyun/products/waf/waf-instance-billing-migration.md)，旧版跨代日志保留要求见[旧版 WAF 日志保留时长迁移核对](knowledge://clouds/aliyun/products/waf/waf-legacy-log-retention-migration.md)。

未核实前不要先删旧采集或旧实例防护：

1. **迁移前只核对**：确认旧实例仍在防护、目标域名仍由旧实例接入、旧采集状态在控制台可见；记录旧资源逻辑 ID、`InstanceId`、`Domain` 与下游 `Outputs`。此时不改两项绑定，也不删除旧资源或旧实例。
2. **先备好新目标**：确认新实例已就绪、目标域名已重新接入该实例；实例就绪与域名接入状态在 WAF 侧核实，不由本资源输出证明。实例级 `LogService`/`LogStorage` 与本资源分开核对，不能互证。
3. **新增或改指前先预览**：官方对 `InstanceId`、`Domain` 均标注必填且不允许更新，改值不是受支持的原地更新。若为保留旧采集而新增指向新实例的资源，或必须沿用旧逻辑 ID 改指，都先创建[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览；确认新增、替换或删除动作与预期一致，且没有未经评估的旧资源修改、替换或删除，再执行。
4. **执行后用控制台核实**：本资源 `Fn::GetAtt` 仅返回 `InstanceId` 与 `Domain`，创建成功或输出回显都不等于新采集已生效。按所引官方日志查询说明进入对应版本 WAF 控制台，用页面筛选条件定位目标域名，核对新日志是否可查；具体入口以控制台为准（WAF 3.0 见[官方日志查询说明](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/query-logs)，WAF 2.0 见[官方日志查询说明](https://help.aliyun.com/zh/waf/web-application-firewall-2-0/user-guide/query-logs)）。
5. **核实前保留旧链路**：不移除旧采集资源、不释放旧实例；模板已指向新实例不等于旧采集仍在或新采集生效。核实后再把业务流量和下游实例 ID 引用切到新实例。
6. **核实后再处理旧配置**：删除本资源是否关闭实际采集或影响已存日志，官方摘录未说明。移除前先用 WAF 控制台实际状态、[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)、ROS `GetResourceType`（`ResourceType` 传完整类型名）或官方支持查证；无法核实且审计要求严格时保留旧资源，并把删除语义列为未决项。

## 与实例级日志配置的区别

`ALIYUN::WAF3::Instance` 的 `LogService` 是实例级日志服务开关，`LogStorage` 是日志存储容量；二者不能证明某个域名的采集已开启，也不能替代本资源。容量选择见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)；保留时长是另一种语义，不由开关或容量证明，旧版 `LogTime` 迁往 WAF 3.0 的延续决策见[旧版 WAF 日志保留时长迁移核对](knowledge://clouds/aliyun/products/waf/waf-legacy-log-retention-migration.md)。本资源与旧版 `ALIYUN::WAF::Instance` 也是不同资源类型，命名空间相同不代表属性通用，不要复制旧版实例的 `WafLog`、`LogStorage`、`LogTime` 等输入。

## 输入与输出边界

- `InstanceId` 与 `Domain` 均为必填 String：前者标识已购 WAF 实例，后者标识已添加到该实例的域名。不要用资源类型短名、实例名称或其他资源的输入代替这两个官方属性名。
- 官方资源定义对本资源的 `Fn::GetAtt` 仅列出 `InstanceId` 与 `Domain`。需要实例 ID 时使用 `{"Fn::GetAtt": ["<日志采集资源>", "InstanceId"]}`；需要域名时同理使用 `Domain`。输出必须指向本资源，不能改为资源自身 `Ref`、直接回显输入参数或另一资源的返回属性。
- 不要虚构 `LogService`、`LogStorage`、日志库、日志项目或采集状态等输出。`InstanceId` 与 `Domain` 只标识操作目标，不表示采集状态或日志已经写入。
- 资源受条件控制时，依赖该资源的 Output 也应使用同一条件，避免在未创建资源的分支中保留无效引用；条件未满足时，不能认定域名采集已经开启。

## 计费与核对边界

官方资源正文未列出本资源的独立计费属性，不应据此推断免费或无新增费用；实例级日志服务与存储容量按其实际计费规则另行核对。完整属性定义与可运行示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)；未覆盖字段可用 ROS `GetResourceType`（`ResourceType` 传完整类型名）核对。WAF OpenAPI 动作元数据不能替代 ROS schema 来推断 `Properties` 或 `Fn::GetAtt`。
