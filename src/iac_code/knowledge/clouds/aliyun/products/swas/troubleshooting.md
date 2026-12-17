# 实例不可用与公网访问异常排查

产品入口与只读查询边界见[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。本页处理 `DATASOURCE::SWAS::Instances` 批量查询（单台 `DATASOURCE::SWAS::Instance` 同理）已经返回结果，但实例不可用或公网访问异常时的条件化判断与排查顺序。查询无结果、输入报错与筛选核对见[存量实例迁移决策](knowledge://clouds/aliyun/products/swas/migration.md)，本页不重复。栈外处置后复查仍见旧状态时的刷新与恢复判断见[栈外处置后的复查与刷新恢复](knowledge://clouds/aliyun/products/swas/refresh-recovery.md)。

## 何时采用

- 批量查询有返回，但列表元素 `Status` 不是运行中，或业务侧反馈公网访问异常、连接超时、网站打不开。
- 迁移前核对存量基线，需要判断哪些实例可作为运行中基线、哪些必须先在栈外处置。
- 要主动找出不可用存量时，用批量数据源的 `Status` 筛选 `Disabled`（筛选属性与完整取值见迁移页），再逐台读 `DisableReason`。
- 查询本身无结果或输入报错时先走迁移页的复核顺序；确认查询配置无误后，再按本页判断实例侧状态。
- 字段层级：`Status`、`DisableReason`、`BusinessStatus`、`DdosStatus` 在批量返回的 `Instances` 列表元素内，不在批量顶层；单台 `DATASOURCE::SWAS::Instance` 平铺返回同名字段，排查口径一致。字段定义与返回层级以官方 [DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances) 与 [DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance) 为准。

## 判断顺序：先状态字段，再网络与业务，最后查询配置

1. 读列表元素的 `Status`（实例状态）。官方枚举含 `Disabled`（不可用），完整取值见迁移页与官方资源定义；不要把 `Disabled` 与 `Stopped`（停止）混为一谈，前者不能按「启动即可恢复」处理。
2. `Status` 为 `Disabled` 时按下节先读 `DisableReason`，属于实例不可用，不是套餐或镜像问题。
3. 公网访问异常时先核对 `DdosStatus`（DDos 状态）与 `BusinessStatus`（服务器状态），再查防火墙、应用监听与域名解析，最后才回到查询配置。不要先改套餐或镜像：升配与换镜像既不解除防护状态，也不解除禁用。
4. `Status` 运行中且 `BusinessStatus` 无异常但公网仍不通时，问题在防护状态、防火墙、应用层或访问入口，而不是套餐算力不足；端口与来源限制边界见[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)。
5. 实例侧排除后再回到查询配置：目标地域、筛选条件、`RefreshOptions` 默认 `Never` 造成的过期结果、单台/批量混用与返回层级取错，复核顺序见[存量实例迁移决策](knowledge://clouds/aliyun/products/swas/migration.md)。

## Status 为 Disabled：先读 DisableReason 再决定基线

- `Disabled` 官方释义为不可用，`Running` 才是运行中；「查询有结果」不等于「实例运行中」，`Disabled` 实例不能直接作为运行中基线继续迁移，也不能据此认为业务仍在正常服务。
- 先读同一列表元素的 `DisableReason`（官方释义「资源被禁用的原因」）确认原因，再决定：先在栈外处置、复查恢复后纳入基线，或本次基线排除该实例。底层 `ListInstances` 接口文档给出的取值为 `FINANCIAL`（因欠费被锁定）、`SECURITY`（因安全原因被锁定）、`EXPIRED`（实例过期）；`SECURITY` 等情形的处置口径按官方文档与控制台指引核实，本页不推断处置步骤，也不把取值清单当校验白名单（[ListInstances](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listinstances)）。
- 官方给出的常见原因是到期与欠费：到期后实例立刻停止服务、自动关机且不能再访问，从到期时间起 15 天内状态为已禁用、数据保留，续费并结清账单后可启动；套餐包含流量包时，账户欠费会导致实例被关停禁用，需充值并结清欠费账单才能重新启用（[状态为已禁用](https://help.aliyun.com/zh/simple-application-server/the-status-of-the-server-in-the-simple-application-server-console-is-disabled)、[到期或欠费说明](https://help.aliyun.com/zh/simple-application-server/product-overview/expiration-and-overdue-payments)）。其他原因按 `DisableReason` 实际取值与官方说明核实。
- 时间窗口影响迁移方案：到期后第 16 天起实例释放、从控制台删除，快照与自定义镜像一并释放且无法恢复（同上官方说明）。已禁用且接近该窗口的旧实例，先保全数据与自定义镜像，再排迁移与切换顺序。剩余天数用返回的 `ExpiredTime`（到期时间）与当前时间比较得出，不要凭 `Status` 或 `DisableReason` 推断还剩几天。
- 核实禁用原因时对照同一列表元素的返回字段：`DisableReason` 给出原因，`ExpiredTime`（到期时间）与 `ChargeType`（计费方式）可用于区分到期、欠费与其他情形；批量 `Instances` 元素与单台平铺返回都含这些明细字段，无需仅为读取到期时间改换数据源。完整字段与取值口径以官方 [DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances) 与 [DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance) 为准。
- 其他非 `Running` 状态（如 `Stopped`、`Resetting`、`Upgrading`，完整清单见迁移页）属停机或过渡态，同样不构成稳定运行基线；等状态稳定后复查再决策。
- 处置在栈外完成：只读数据源不创建、不修改、不接管实例，也不能解除禁用；改筛选或刷新策略都不是修复。处置完成后按[复查与刷新恢复](knowledge://clouds/aliyun/products/swas/refresh-recovery.md)刷新复查，确认同一实例的 `Status` 与 `DisableReason` 再建立基线。
- 需要进一步定位实例内部异常时用官方[实例健康诊断](https://help.aliyun.com/zh/simple-application-server/user-guide/instance-health-diagnostics)，其前提是实例处于运行中；`Disabled` 实例先在栈外恢复，再做诊断。

## 公网访问异常：先核对 DdosStatus，不先改套餐或镜像

- `DdosStatus` 是查询返回的 DDos 状态字段。官方 DDoS 基础防护说明：轻量应用服务器默认免费获得不超过 5 Gbps 的防御能力（实际阈值以 DDoS 防护控制台为准）；攻击流量带宽（BPS）超过防御能力时公网 IP 进入黑洞状态，阿里云黑洞策略暂时屏蔽互联网入方向流量；流量符合攻击流量特征或入方向流量达到设置的清洗阈值时触发流量清洗，正常业务流量达到阈值也会被清洗（[DDoS基础防护](https://help.aliyun.com/zh/simple-application-server/user-guide/anti-ddos-origin-basic)）。黑洞与清洗都表现为公网不可达或不稳定，而实例自身可能仍在运行。
- 因此公网访问异常先核对 `DdosStatus`，确认是否处于防护相关状态再决定后续动作。黑洞时长与解封口径以该官方文档与阿里云黑洞策略为准，本页不推断，也不承诺手动解封。升配或换镜像不改变防护状态，升配反而引起重启（升级影响见[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)）。
- `DdosStatus` 常见取值（官方 `ListInstances` 返回参数）：`Normal`（正常）、`BlackHole`（黑洞中）、`Defense`（清洗中）。取 `BlackHole` 或 `Defense` 时按防护侧口径处置并复查，取 `Normal` 才继续查防火墙、应用监听与解析；完整取值见官方 [ListInstances](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listinstances)，不按摘录做校验白名单。
- 同时核对 `BusinessStatus`（服务器状态）与 `Status`，把三类问题分开：实例不可用（`Disabled` 等）、业务状态异常、查询配置问题（地域、筛选、刷新与返回层级）。`BusinessStatus` 的常见取值（底层 `ListInstances` 接口给出）为 `Normal`（正常）、`Expired`（到期）、`Overdue`（欠费）：`Expired`/`Overdue` 与 `Status` 为 `Disabled` 相互印证，先在栈外续费或结清欠费再复查，不要把业务状态异常当成查询配置问题去改筛选。ROS 资源文档对这三个状态字段只给出释义，可能值与处置口径以官方 [ListInstances](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listinstances) 与产品文档为准。
- 防护状态排除后再按顺序查：防火墙端口与来源限制（默认放行端口、25 端口禁用等边界见[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)；仅特定 IP 不通时按[特定IP地址无法访问](https://help.aliyun.com/zh/simple-application-server/support/my-simple-application-server-cannot-be-accessed-from-specific-ip-addresses)核对防火墙端口放行与限制 IP 来源网段）→ 应用是否监听对应端口 → 域名解析与上游访问配置是否仍指向旧公网 IP、访问入口与查询返回的 `PublicIpAddress` 是否一致（固定公网 IP 不能更改或转移，见迁移页）。
- 存量属多公网 IP 型（`MULTI_IP`）时，访问入口不要只按 `PublicIpAddress` 单值判断：一并核对返回的 `NetworkAttributes`（网络返回信息，List）与实例实际公网 IP 清单，内部字段按官方资源定义解析；套餐类型判断见[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)。

## 对迁移基线与切换的影响

- 基线只纳入确认可用的实例：`Disabled` 实例先按上节分流，恢复后重新查询再纳入；把不可用实例当作运行中基线，会让新建规格、镜像与切换清单建立在错误前提上。
- 基线把 `Status`、`BusinessStatus`、`DisableReason`、`DdosStatus` 作为可用性证据，与 `PlanId`、`ResourceSpec`、`Image`、公网/内网 IP 一起构成切换依据（记录项见迁移页）。
- 公网访问异常未定位前不要切换域名解析或上游流量，避免把防护状态或业务状态问题带到新实例；切换顺序与旧实例保护见[存量实例迁移决策](knowledge://clouds/aliyun/products/swas/migration.md)。

## 易错边界

- 把「查询有返回」当作「实例可用」：批量顶层 `InstanceIds` 只是 ID 列表，状态字段在 `Instances` 列表元素内，单台数据源才平铺返回。
- 只读 `Status` 不读 `DisableReason`，无法判断禁用原因与处置路径；把 `Disabled` 当 `Stopped` 处理，或试图用数据源、`RefreshOptions` 解除禁用。
- 用 `Status` 筛 `Running` 后认为其余实例都正常：筛选只缩小查询范围，不解释异常原因，也不覆盖 `BusinessStatus` 与 `DdosStatus`。
- 公网不通先升配或换镜像：既不改防护状态，也不解决防火墙来源限制与应用监听问题。
- 对批量顶层取 `DisableReason` 等单机字段，或把单台平铺字段层级套到批量结果上。
- 把 `DdosStatus`、`BusinessStatus`、`DisableReason` 当作创建类资源可写属性：它们是只读查询的返回字段，创建类资源支持的属性另按各自资源定义核对。
- 按过期结果判断状态：默认 `Never` 的旧返回不是未恢复证据，刷新触发与恢复判断见[复查与刷新恢复](knowledge://clouds/aliyun/products/swas/refresh-recovery.md)。
- 把 `DisableReason` 当处置动作：它是原因字段，不是解禁操作；具体解禁、续费或工单口径以官方文档与控制台为准。
- 按摘录推断官方未列出的取值，或把取值清单当校验白名单：`DdosStatus`、`BusinessStatus`、`DisableReason` 的取值与处置以官方文档为准。
