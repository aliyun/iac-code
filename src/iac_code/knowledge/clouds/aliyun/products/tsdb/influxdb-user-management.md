# 管理 TSDB for InfluxDB 用户

本文覆盖 `ALIYUN::TSDB::InfluxDBUser` 的账号类型选择、场景化权限判定、数据库授权、模板输入、密码轮换、身份/归属迁移、敏感值与输出引用。返回 [时间序列数据库 TSDB 产品入口](knowledge://clouds/aliyun/products/tsdb/tsdb.md)。

## 何时采用

- 已有 TSDB for InfluxDB 实例，需要为应用或人员创建数据库账号时使用本资源；不要为了创建账号而新建实例。
- 需要系统级管理能力时选择 `UserType: admin`；仅需访问指定数据库时选择 `UserType: normal`，并按最小权限授权。
- 维护既有账号要轮换密码、调整普通账号授权、改名、换实例或变更账号类型时，先区分可原地调整的配置与需要新建账号并切换消费方的身份/归属迁移，不要一律只改模板后更新原栈。

## 场景化账号与权限判定

- 先按职责确定类型：确需系统级管理才选 `UserType: admin`；仅访问指定库的只写采集、只读看板、读写应用、任务或报表选 `UserType: normal`。不要因同一实例有多种访问形态，就把所有账号统一升级为管理员。
- 普通账号按“目标库 + 实际操作”逐项选择权限：只写入的采集程序对应 `write`，只读的看板或报表对应 `read`，同一账号确需在同一数据库读写时才用 `all`。`all` 只表示该库读写权限，不是管理员权限或全库系统权限。
- 多库访问不要合并成宽授权：在 `DatabasePermissions` 中逐库填写 `DBName`，并分别为该库选择 `read`、`write` 或 `all`；多职责混用同一账号时，优先按职责拆分账号。
- `admin` 不叠加库级授权；`DatabasePermissions` 仅在 `UserType: normal` 时生效。系统管理和应用访问分别用管理员账号与普通账号，不要用管理员账号承载应用流量。
- 授权不等于建库：先确认目标数据库在目标实例上实际存在，再为普通账号配置授权；账号创建成功不能证明数据库已创建。建库与实例依赖见[创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。

### 场景核对清单

1. 明确该账号是否确需系统级管理；仅需访问指定数据库时选 `normal`。
2. 列出该账号要访问的每个 `DBName`，并逐库确认实际操作是读、写还是读写。
3. 只为实际需要的库配置 `DatabasePermissions`，每库分别选择 `read`、`write` 或 `all`；只有确需同库读写才选 `all`。
4. 管理员账号不配置 `DatabasePermissions`；普通账号不借管理员身份绕过库级最小授权。
5. 核对目标实例引擎、目标库存在性与账号权限边界；授权配置不能替代建库或运行时连通性验证。

账号类型、库级授权生效条件与 `read`、`write`、`all` 取值以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)为准；不推断官方未列出的权限组合或校验规则。

## 账号输入与约束

- 必填输入为 `InstanceId`、`UserName`、`Password`、`UserType`。
- `InstanceId` 必须指向 TSDB for InfluxDB 实例。实例来自调用方时用 String 参数传入并确认引擎与环境；实例由同一栈创建时，也先确认引擎再建立用户依赖。实例别名、连接地址或订单 ID 不能替代实例 ID。
- 用 ROS 参数承载外部输入时，核对语义绑定：`InstanceId`、`UserName`、`Password`、`UserType` 均为 String，分别绑定实例 ID、用户名、密码和账号类型；`DatabasePermissions` 是可选 List，需传入时用 Json 参数承载列表。契约要求外部输入时勿改为字面量，仍用 `Ref`。不要把实例 ID、用户名、密码、账号类型、授权列表、流程开关或建库输入交叉绑定，`DBName`、`Permission` 是列表项字段而非资源顶层属性。
- 资源属性表“必须/可选”不等于参数元数据：必填输入用无 `Default` 参数表达，未传值时 ROS 才报错；`Required` 仅影响前端展示、不影响校验，不要把资源必填改写成 `Required: true`，也不要因 `DatabasePermissions` 可选而漏掉部署契约要求的授权列表（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- `UserName` 长度 1–16，以小写英文字母开头，以小写英文字母或数字结尾，可包含小写英文字母、数字和下划线 `_`。
- `Password` 长度 8–32，可包含英文字母、数字和特殊字符；勿把“可包含”推断为必须同时包含每类字符。官方中英文摘录给出的常见特殊字符示例分别为 `!@#$%^*()_+-=` 和 `!@#$%^&*()_+-=`；完整定义和实际校验以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)为准，不要把任一示例当作唯一白名单，也不要写入明文默认值或输出。敏感密码宜由无默认值参数传入并设置 `NoEcho`。
- `UserType` 是必填字符串属性，官方取值为 `normal`（普通用户）或 `admin`（管理员），权限边界不同，不要互相替代。创建时即确定类型，不能省略该属性；类型变更按“身份与归属迁移分流”处理。

## 数据库授权

- 本资源只创建账号并可为普通账号配置授权，不创建数据库；授权列表中的 `DBName` 不是建库成功的证据。建库职责、实例依赖和命名排查见[创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。
- `DatabasePermissions` 为可选列表，仅 `UserType: normal` 时生效；`admin` 不要指定。
- 每个列表项包含 `DBName` 与 `Permission`：`DBName` 长度 1–64，以小写英文字母开头，以小写英文字母或数字结尾，可包含小写英文字母、数字和下划线 `_`；`Permission` 可取 `read`（读）、`write`（写）、`all`（读写）。
- 该属性在资源 schema 中为 List，`DBName`、`Permission` 是列表项字段，不是资源顶层属性；敏感授权信息避免明文默认值，宜由无默认值输入传入并设置 `NoEcho`。
- 仅授予实际需要的数据库权限；管理员账号不要再叠加库级授权。

## 可原地更新的配置

[官方资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)将 `Password`、`DatabasePermissions` 标记为允许更新，将 `UserName`、`InstanceId`、`UserType` 标记为不可更新。模板层面的原地变更只适用于密码与普通账号的库级授权，不适用于用户名、实例归属或账号类型；更新标记也不说明更新失败或遇到不可更新字段时的替换行为。

- 密码轮换：保持账号名、实例 ID 和账号类型不变时，更新模板中的 `Password` 并更新原栈是官方允许的更新路径。仍须用无默认值敏感参数承载并保持 `NoEcho`；轮换前盘点使用该账号的应用连接、脚本、任务与监控配置，生效后逐项切换并验证。官方文档未说明轮换生效时间、存量会话是否失效、失败回滚方式或新旧密码并行生效时间；回退安排需另行核对和设计，不要假定改回模板即自动恢复。
- 普通账号库级授权调整：`DatabasePermissions` 允许更新且仅普通账号生效；以最终授权列表表达目标权限，调整前确认目标数据库在目标实例上实际存在、权限符合最小授权目标。授权调整不创建数据库，也不能改变账号类型；管理员账号不使用该列表。
- 密码与授权可以在同一次栈更新中调整；两者均不改变账号身份与实例归属。

## 身份与归属迁移分流

账号改名（修改 `UserName`）、迁往另一实例（修改 `InstanceId`）或变更账号类型（修改 `UserType`）都不是原地更新。不要假定“只改模板后更新原栈”会让既有账号原地改名、换实例或换类型，也不要期待账号、授权或消费关系自动迁移。

变更不可更新字段前，先完成以下核对，未确认前不要执行栈更新：

1. 官方替换语义：核对当前[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)与 `GetResourceType` 的更新、替换策略，确认 ROS 对该变更实际执行替换、拒绝还是其他行为，以及旧账号会被删除、保留还是与新账号并存。属性表本身不能证明替换一定发生，也不能证明权限自动迁移。
2. 旧账号消费方：盘点应用连接串、写入与查询任务、告警、报表、脚本和人工使用方；只检查当前栈内引用不足以证明没有外部消费方，需同时确认切换顺序、凭据更新方式和验证标准。
3. 目标实例与授权：改名不改变实例归属；换实例前确认目标实例存在、属于目标账号与地域且实际引擎为 TSDB for InfluxDB，普通账号的目标授权库也需在目标实例上核对存在。网络、白名单和运行时连通性另行验证。实例复用与依赖见[组织 TSDB 实例、数据库与用户](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)。
4. 回退安排：记录旧账号引用、新账号授权范围和切换步骤；保留旧账号与旧授权直至新账号验证通过，明确回退触发条件，不要在同一次变更中同时清理旧账号，也不要把回退寄托在“改回模板即自动恢复”。

迁移路径：按新身份另行创建新账号——新 `UserName` 或目标 `InstanceId`，以及所需 `UserType`；普通账号按目标实例上实际存在的数据库重新配置 `DatabasePermissions` 与新密码，不假定原实例库名在目标实例同名同状态。目标实例上的建库与迁移另见[创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。

账号类型变更同理：已有普通账号提升为管理员，或管理员降为普通账号时，创建所需类型的新账号并调整应用连接和账号引用；新账号为 `normal` 时按目标数据库重新配置 `DatabasePermissions`，为 `admin` 时不叠加库级授权。创建账号时就按最小权限确定类型：仅需访问指定数据库选择 `normal`，确需系统级管理才选择 `admin`。

改名或换实例与密码轮换、授权调整叠加时分开处理：密码可在既有账号上原地更新，也可在新账号创建时设置；改名或换实例本身走新账号迁移路径，授权按目标实例重新核对。不要把身份迁移与可原地调整的配置混在同一次不可更新字段变更中。旧账号的停用或清理属于账号治理决策，需另行确认；官方资源文档未说明账号替换、权限自动迁移或旧账号下线行为，不要在模板或更新计划中假定这些效果。

## 返回值与输出引用

- 可用 `Fn::GetAtt` 返回 `InstanceId`、`UserName`、`UserType`。需要向下游输出实例 ID 时，读取本资源的 `InstanceId` 返回属性；官方资料未说明 `Ref` 该资源会返回什么，不要假定 `Ref` 资源逻辑 ID 等同于实例 ID，也不要用输入参数替代资源返回值。
- 这些返回属性属于本创建型资源；若改用只读查询账号信息，另查该查询资源支持的返回属性，不能把创建资源输出推广到查询。输出异常时直接核对 `Fn::GetAtt` 的资源目标与属性名。
- 本页不验证账号权限、实例状态、数据库存在性或运行时连通性。

## 官方定义核对

- 任一官方入口未返回或未覆盖所需结论时，不据此判定本资源、属性、更新边界或返回值不受支持；换用其他官方 ROS 资料交叉核对，仍无法确认的替换行为、错误码或属性约束保持待查，不要猜写。不可更新字段变更前的官方语义核对未完成时，不得把核对缺口当作跳过核对或执行栈更新的理由。

## 官方资料

- [ALIYUN::TSDB::InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)
