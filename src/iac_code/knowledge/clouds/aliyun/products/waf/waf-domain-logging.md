# 按域名开启 WAF 日志采集

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于用 `ALIYUN::WAF::LogServiceEnable` 为已添加到 WAF 的指定域名开启日志采集，支撑审计与攻击排查；用途、属性、更新约束与输出依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)。先按「最短决策序」分流只读核对与配置执行，再逐项定位核实来源；换实例的删除边界见「换实例迁移」。

## 最短决策序

按序命中即停：先分流，再按场景走对应路径，不逐页通读。

1. **分流：查状态还是执行配置**。只读核对实例、域名接入或采集是否生效 → 查 WAF 控制台实例信息、域名配置、日志查询（实例 ID 可用 `DescribeInstanceInfo`），不声明本资源，到此为止。由栈开启采集、执行配置或把采集改指新实例 → 按第 2 步继续。
2. **配置快速路径（仅改类型/输入绑定/条件，不换实例也不改域名）**。草稿已给全条件与参数时本页即终点：按「采用条件与资源依赖」核前置、按「输入与输出边界」核必填与输出，保留调用方命名与原有字段、不补通用元数据；不读其他 WAF 专题、不全局检索、不重开官方 URL、不另发 `GetResourceType`。有未列字段或冲突才查上方官方资源文档或 ROS `GetResourceType`（传完整类型名），重试与网络错误按入口「按决策顺序查阅专题」第 7 条。同栈新建 WAF3 实例的字段才读[模板专题](knowledge://clouds/aliyun/products/waf/waf-instance-template.md)。换实例或改域名 → 第 3 步起。
3. **核旧链路（执行迁移的第一项查询）**。在 WAF 控制台确认旧实例仍在防护、目标域名仍由旧实例接入、旧采集可见；记录旧资源逻辑 ID、`InstanceId`、`Domain` 与下游 `Outputs`。此时不改绑定、不删旧资源。首次开启无旧链路则跳过，按「采用条件与资源依赖」核前置。
4. **核新目标（第二项查询）**。在 WAF 控制台确认新实例就绪、目标域名已重新接入该实例。实例级 `LogService`/`LogStorage`、实例查询结果与本资源输出都不能互证采集生效。
5. **落模板并预览更改集**。`InstanceId`、`Domain` 必填且不允许更新，绑定与输出按「输入与输出边界」核对。为保留旧采集而新增指向新实例的资源，或沿用旧逻辑 ID 改指，都先预览[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)，确认新增/替换/删除动作与预期一致，且无未经评估的旧资源修改、替换或删除。
6. **执行后另核生效**。`Fn::GetAtt` 仅回传 `InstanceId` 与 `Domain`，创建成功或输出回显不证明采集生效；按域名在对应版本 WAF 控制台日志查询核实新日志（[WAF 3.0 日志查询](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/query-logs)、[WAF 2.0 日志查询](https://help.aliyun.com/zh/waf/web-application-firewall-2-0/user-guide/query-logs)），用页面筛选条件定位目标域名，具体入口以控制台为准。
7. **未核实前保留旧链路**。不删旧采集资源、不释放旧实例、不撤旧实例防护；模板已指向新实例不等于旧采集仍在或新采集生效。核实后再切业务流量与下游实例 ID 引用，最后处置旧配置；删除语义未核实时保留旧资源（见「换实例迁移」）。

## 采用条件与资源依赖

按「实例 → 域名 → 采集」的先后核前置，任一项未满足都不能靠改模板或重试补齐：

- 本资源由栈执行“开启指定域名日志采集”的配置动作，不是只读查询，也不购买实例、不接入域名。
- 实例：已购 WAF 实例。`InstanceId`（String，必填）填实例 ID，可用 `DescribeInstanceInfo` 查询核实；该 API 只确认输入，不能替代 ROS 的开启动作。复用已有实例时以既有实例的实例 ID 标识目标；同栈新建 WAF3 实例时，从实例资源实际支持的 `InstanceId` 输出引用，并建立所需创建依赖。不要填实例名称或资源逻辑 ID。
- 域名：`Domain`（String，必填）必须填该实例侧已添加的域名名称。取得实例 ID 或通过参数校验都不会自动满足此前提；同栈还负责域名接入时，必须先保证接入完成再执行本资源，仅声明顺序或引用实例 ID 不能证明域名已添加。
- 采集：两项属性的“允许更新”均为**否**，更新既有模板时仍需保留两项必填属性。更换实例或域名不是受支持的原地更新，先按官方资源文档或 ROS `GetResourceType` 核对栈变更与替换影响，切换顺序见顶部「最短决策序」，删除边界见「换实例迁移」。

新建实例的选型见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)，存量旧版实例维护见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。

## 换实例迁移：删除边界

适用于旧版升级到 WAF 3.0、计费迁移释放重建等导致 `InstanceId` 变化、模板已有本资源的场景：决定何时把采集指向新实例、何时移除旧配置，避免审计断档。顺序按顶部「最短决策序」，本节只补充删除边界。实例迁移总体顺序见[WAF 3.0 实例计费迁移与存量保护](knowledge://clouds/aliyun/products/waf/waf-instance-billing-migration.md)，旧版跨代日志保留要求见[旧版 WAF 日志保留时长迁移核对](knowledge://clouds/aliyun/products/waf/waf-legacy-log-retention-migration.md)。

- **删除语义未决**：删除本资源是否关闭实际采集或影响已存日志，官方摘录未说明。移除前先用 WAF 控制台实际状态、上方官方资源文档、ROS `GetResourceType`（传完整类型名）或官方支持查证；无法核实且审计要求严格时保留旧资源，并把删除语义列为未决项。

## 与实例级日志配置的区别

`ALIYUN::WAF3::Instance` 的 `LogService`（日志服务开关）与 `LogStorage`（存储容量）不能证明某个域名已开启采集，也不能替代本资源，取值与容量见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)；保留时长是另一种语义，旧版 `LogTime` 的跨代延续见[旧版 WAF 日志保留时长迁移核对](knowledge://clouds/aliyun/products/waf/waf-legacy-log-retention-migration.md)。本资源与旧版 `ALIYUN::WAF::Instance` 命名空间相同但属性不通用，不要复制 `WafLog`、`LogStorage`、`LogTime` 等输入。

## 输入与输出边界

- 官方属性名固定为 `InstanceId`、`Domain`（必填 String，含义见「采用条件与资源依赖」），不要用资源类型短名、实例名称或其他资源的输入代替。调用方显式绑定优先于命名规则；未显式绑定的参数按调用方命名规则核对，不套用另一资源输入。
- 属性必填只约束 `Properties`，不等于新增参数字段。外部输入按调用方给定的命名、类型与字段声明；无默认值必填参数省略 `Default`，未要求时不添加 `Required`（仅影响控制台必填展示，不参与参数校验）或其他元数据（[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 官方资源定义对本资源的 `Fn::GetAtt` 仅列出 `InstanceId` 与 `Domain`。需要实例 ID 时使用 `{"Fn::GetAtt": ["<日志采集资源>", "InstanceId"]}`，需要域名时同理使用 `Domain`。输出必须指向本资源，不能改为资源自身 `Ref`、直接回显输入参数、另一资源的返回属性，或只读查询（如 `DescribeInstanceInfo`）返回的状态字段。
- 不要虚构 `LogService`、`LogStorage`、日志库、日志项目或采集状态等输出。`InstanceId` 与 `Domain` 只标识操作目标，不表示采集状态或日志已经写入。
- 资源受条件控制时，依赖该资源的 Output 也应使用同一条件，避免在未创建资源的分支中保留无效引用；条件未满足时，不能认定域名采集已经开启。

## 计费与核对边界

官方正文未列出本资源的独立计费属性，不据此推断免费或无新增费用；实例级日志服务与存储容量按其实际计费规则另核。完整属性定义与可运行示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)，未覆盖字段用 ROS `GetResourceType`（传完整类型名）核对；WAF OpenAPI 动作元数据不能替代 ROS schema 推断 `Properties` 或 `Fn::GetAtt`。
