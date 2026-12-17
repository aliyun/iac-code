# 管理 TSDB for InfluxDB 用户

本文覆盖 `ALIYUN::TSDB::InfluxDBUser` 的账号类型、权限判定、数据库授权、模板输入、用户名格式排查、密码轮换、身份/归属迁移、敏感值与输出引用。返回 [时间序列数据库 TSDB 产品入口](knowledge://clouds/aliyun/products/tsdb/tsdb.md)。

## 何时采用

- 已有 TSDB for InfluxDB 实例，需要为应用或人员创建数据库账号时使用本资源；不要为了创建账号而新建实例。
- 需要系统级管理能力时选择 `UserType: admin`；仅需访问指定数据库时选择 `UserType: normal`，并按最小权限授权。
- 维护既有账号要轮换密码、调整授权、改名、换实例或变更类型时，先区分可原地调整的配置与需新建账号并切换消费方的迁移，不要一律只改模板后更新原栈。

## 场景化账号与权限判定

- 先按职责定类型：确需系统级管理才选 `UserType: admin`；仅访问指定库的只写采集、只读看板、读写应用、任务或报表选 `UserType: normal`，不要因实例访问形态多样就把所有账号统一升级为管理员。
- 普通账号按“目标库 + 实际操作”逐项选权限：只写采集用 `write`，只读看板或报表用 `read`，同一账号确需在同一库读写才用 `all`；`all` 只表示该库读写权限，不是管理员或全库系统权限。
- 多库访问不合并成宽授权：在 `DatabasePermissions` 中逐库填写 `DBName`，分别选 `read`、`write` 或 `all`；多职责混用同一账号时优先按职责拆分账号。
- `admin` 不叠加库级授权；`DatabasePermissions` 仅在 `UserType: normal` 时生效。系统管理和应用访问分别用管理员账号与普通账号，不要用管理员账号承载应用流量。
- 授权不等于建库：先确认目标库在目标实例上实际存在，再为普通账号配置授权；账号创建成功不能证明数据库已创建，建库依赖见[创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。

落地顺序：定账号类型→逐库列出 `DBName` 与实际操作→按库最小授权→核对实例引擎与库存在性。账号类型、授权生效条件与 `read`、`write`、`all` 取值以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)为准；不推断官方未列出的权限组合或校验规则。

## 账号输入与约束

- 必填输入为 `InstanceId`、`UserName`、`Password`、`UserType`。
- `InstanceId` 必须指向 TSDB for InfluxDB 实例：外部传入用 String 参数并确认引擎与环境；同栈创建也先确认引擎再建立依赖。实例别名、连接地址或订单 ID 不能替代实例 ID。
- ROS 参数承载外部输入时核对语义绑定：`InstanceId`、`UserName`、`Password`、`UserType` 均为 String；`DatabasePermissions` 是可选 List，需传入时用 Json 参数承载。外部输入仍用 `Ref` 绑定对应参数，勿改字面量；不要交叉绑定实例 ID、用户名、密码、账号类型、授权列表、流程开关或建库输入，`DBName`、`Permission` 是列表项字段。
- 参数元数据与资源属性表分开：外部必填输入用无 `Default` 参数表达，未传值时 ROS 才报错；`Required` 仅控前端必填展示、不参与校验；需求写“必填参数”不等同于要求写 `Required: true`，未明确点名时不添加。契约限定枚举取值时用 `AllowedValues`，即使只剩一个业务取值也不设置 `Default`，契约未要求的参数字段不额外添加；契约明确传入的 `DatabasePermissions` 勿因资源可选漏掉（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- `UserName` 的长度、首尾字符与字符集约束逐项判定见下节。
- `Password` 长度 8–32，可包含英文字母、数字和特殊字符；勿把“可包含”推断为必须同时包含每类字符。官方中英文摘录的常见特殊字符示例分别为 `!@#$%^*()_+-=` 与 `!@#$%^&*()_+-=`，完整校验以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)为准；不把任一示例当唯一白名单，不写入明文默认值或输出，敏感密码宜由无默认值参数传入并设置 `NoEcho`。
- `UserType` 是必填字符串属性，官方取值为 `normal`（普通用户）或 `admin`（管理员），权限边界不同不能互相替代；创建时即确定，不能省略，类型变更按迁移分流处理。

## 用户名格式故障的条件化定位

模板可解析、`UserName` 有值但账号创建失败并指向用户名时，不要只查非空，也不要把 `DatabasePermissions` 列表项 `DBName` 的 1–64 字符上限套到账号名：库名与账号名是不同语义字段，官方上限分别为 64 与 16。

对给定 `UserName` 按以下顺序逐项判定，全部满足才合规；定位到首个不满足项后仍核对其余项，避免漏掉叠加问题：

1. 长度：1–16 个字符。17 个字符的账号名即使其余字符全部合规也超限；空值属必填缺失，不是格式问题。
2. 首字符：必须是小写英文字母；数字或下划线开头不合规。
3. 尾字符：必须是小写英文字母或数字；下划线结尾不合规。
4. 字符集：只能包含小写英文字母、数字和下划线 `_`；大写字母、连字符、中文、空格等均不合规。

常见示例：`a`、`app_metrics` 合法；`app_` 尾字符不合规，`2app` 首字符不合规，`AppMetrics` 含大写字母不合规，`app-metrics` 含连字符不合规。示例不是白名单；完整定义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)为准。

用户名格式问题不混同其他故障：`Password` 另有 8–32 长度与字符集约束；库级授权问题核对 `DBName`、`Permission` 与 `UserType: normal` 生效条件；实例问题核对 `InstanceId` 与引擎。先按报错定位字段再套对应约束；修正后仍失败，再核对 `Ref` 是否把库名、流程开关等业务值接到 `UserName`，库名规则见[创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。

## 数据库授权

- 本资源只建账号并可为普通账号配置授权，不建库；授权列表中的 `DBName` 不是建库成功证据，建库职责与命名排查见[创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。
- `DatabasePermissions` 为可选列表，仅 `UserType: normal` 时生效；`admin` 不要指定。
- 每个列表项包含 `DBName` 与 `Permission`：`DBName` 长度 1–64，小写英文字母开头，小写英文字母或数字结尾，可含小写英文字母、数字和下划线 `_`；`Permission` 可取 `read`（读）、`write`（写）、`all`（读写）。
- schema 中该属性为 List，`DBName`、`Permission` 是列表项字段；敏感授权同样避免明文默认值。
- 仅授予实际需要的数据库权限；管理员账号不叠加库级授权。

## 可原地更新的配置

[官方资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)将 `Password`、`DatabasePermissions` 标记为允许更新，`UserName`、`InstanceId`、`UserType` 不可更新。原地变更只适用于密码与普通账号库级授权；更新标记不说明失败或遇到不可更新字段时的替换行为。

- 密码轮换：账号名、实例 ID 与账号类型不变时，更新模板 `Password` 并更新原栈是官方允许的路径；仍用无默认值敏感参数并保持 `NoEcho`。轮换前盘点应用连接、脚本、任务与监控，生效后逐项切换验证。官方未说明轮换生效时间、存量会话是否失效、失败回滚或新旧密码并行期，回退另行设计，不假定改回模板即自动恢复。
- 普通账号库级授权调整：`DatabasePermissions` 允许更新且仅普通账号生效；以最终授权列表表达目标权限，调整前确认目标库实际存在且符合最小授权目标。授权调整不建库、不改账号类型；管理员账号不使用该列表。
- 密码与授权可在同一次栈更新中调整，两者均不改变账号身份与实例归属。

## 身份与归属迁移分流

账号改名（改 `UserName`）、迁往另一实例（改 `InstanceId`）或变更账号类型（改 `UserType`）都不是原地更新；不要假定“只改模板后更新原栈”可让既有账号原地改名、换实例或换类型，也不要期待授权或消费关系自动迁移。

变更不可更新字段前先完成以下核对，未确认前不执行栈更新：

1. 官方语义：核对当前[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)与 `GetResourceType` 的更新、替换策略，确认实际执行替换、拒绝还是其他行为，旧账号被删除、保留还是并存；属性表不能证明替换必然发生或权限自动迁移。
2. 消费方：盘点应用连接串、读写任务、告警、报表、脚本与人工使用方；只查栈内引用不足，需确认切换顺序、凭据更新方式与验证标准。
3. 目标实例与授权：改名不改变实例归属；换实例前确认目标实例存在、属于目标账号与地域且引擎为 TSDB for InfluxDB，普通账号的目标授权库在目标实例上核对存在；网络、白名单与连通性另行验证，实例复用见[组织 TSDB 实例、数据库与用户](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)。
4. 回退：记录旧账号引用、新账号授权范围、切换步骤与触发条件；保留旧账号与旧授权直至新账号验证通过，不在同一次变更中清理旧账号，不把回退寄托在“改回模板即自动恢复”。

迁移路径：按新身份创建新账号（新 `UserName`、目标 `InstanceId` 与所需 `UserType`）；普通账号按目标实例上实际存在的数据库重新配置 `DatabasePermissions` 与新密码，不假定原实例库名在目标实例同名同状态，建库另见[创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。类型变更同理：创建所需类型的新账号并调整连接与引用；`normal` 重新配置授权，`admin` 不叠加库级授权。

改名或换实例与密码轮换、授权调整叠加时分开处理：密码可在既有账号原地更新，也可在新账号创建时设置；改名或换实例走迁移路径，授权按目标实例重新核对。旧账号停用或清理属账号治理决策；官方未说明账号替换、权限自动迁移或旧账号下线行为，不要在模板或更新计划中假定这些效果。

## 返回值与输出引用

- 可用 `Fn::GetAtt` 返回 `InstanceId`、`UserName`、`UserType`。向下游输出实例 ID 时读取本资源的 `InstanceId`；官方资料未说明 `Ref` 本资源的返回值，不要假定 `Ref` 资源逻辑 ID 等同实例 ID，也不要用输入参数替代资源返回值。
- 这些返回属性属于本创建型资源；改用只读查询账号时另查该查询资源支持的返回属性，不能把创建资源输出推广到查询。输出异常时核对 `Fn::GetAtt` 的资源目标与属性名。
- 本页不验证账号权限、实例状态、数据库存在性或运行时连通性。

## 官方定义核对

- 官方入口未返回或未覆盖所需结论时，不据此判定资源、属性、更新边界或返回值不受支持，也不据不完整摘录断言整页缺失；换用其他官方 ROS 资料交叉核对，仍无法确认的替换行为、错误码或属性约束保持待查。不可更新字段变更前的官方语义核对未完成时，不得把核对缺口当作跳过核对或执行栈更新的理由。

## 官方资料

- [ALIYUN::TSDB::InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)
