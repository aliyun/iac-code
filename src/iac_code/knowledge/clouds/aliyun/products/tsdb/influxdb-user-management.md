# 管理 TSDB for InfluxDB 用户

本文覆盖 `ALIYUN::TSDB::InfluxDBUser` 的账号类型选择与变更、数据库授权、敏感值、返回值与更新边界。返回 [时间序列数据库 TSDB 产品入口](knowledge://clouds/aliyun/products/tsdb/tsdb.md)。

## 何时采用

- 已有 TSDB for InfluxDB 实例，需要为应用或人员创建数据库账号时使用本资源；不要为了创建账号而新建实例。
- 需要系统级管理能力时选择 `UserType: admin`；仅需访问指定数据库时选择 `UserType: normal`，并按最小权限授权。

## 账号输入与约束

- 必填输入为 `InstanceId`、`UserName`、`Password`、`UserType`。
- `InstanceId` 必须指向 TSDB for InfluxDB 实例。实例来自调用方时用 String 参数传入并确认引擎与环境；实例由同一栈创建时，也先确认引擎再建立用户依赖。
- `UserName` 长度 1–16，以小写英文字母开头，以小写英文字母或数字结尾，可包含小写英文字母、数字和下划线 `_`。
- `Password` 长度 8–32，可包含英文字母、数字和特殊字符；不要把“可包含”推断为必须同时包含每类字符。官方中英文摘录给出的常见特殊字符示例分别为 `!@#$%^*()_+-=` 和 `!@#$%^&*()_+-=`；完整定义和实际校验以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)为准，不要把任一示例当作唯一白名单，也不要写入明文默认值。敏感密码宜由无默认值参数传入并设置 `NoEcho`。
- `UserType` 是必填字符串属性，官方取值为 `normal`（普通用户）或 `admin`（管理员），权限边界不同，不要互相替代（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)）。账号类型需要由部署方选择，或模板契约要求外部输入、用取值限制表达时，声明 String 参数并按官方取值或契约明确给出的子集设置 `AllowedValues`，资源属性引用该参数；即使当前业务固定为 `normal`，也不要因取值唯一而省略参数化。只有部署契约明确不需要外部选择且业务固定时，才直接写入字面量。无论哪种写法都不要省略该属性。

## 数据库授权

- 本资源只创建账号并可为普通账号配置授权，不创建数据库；授权列表中的 `DBName` 不是建库成功的证据。建库职责、实例依赖和命名排查见[创建与排查 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)。
- `DatabasePermissions` 为可选列表，仅 `UserType: normal` 时生效；`admin` 不要指定。
- 每个列表项包含 `DBName` 与 `Permission`：`DBName` 长度 1–64，以小写英文字母开头，以小写英文字母或数字结尾，可包含小写英文字母、数字和下划线 `_`；`Permission` 可取 `read`（读）、`write`（写）、`all`（读写）。
- 该属性在资源 schema 中为 List。若调用方提供整份授权列表，用专用 Json 类型 ROS 参数承载并在资源属性中原样引用；`DBName`、`Permission` 是列表项字段，不是资源顶层属性，也不要拆成多个顶层参数；敏感列表宜由无默认值参数传入并设置 `NoEcho`。
- 仅授予实际需要的数据库权限；管理员账号不要再叠加库级授权。

## 账号类型变更决策

- 官方资源属性表将 `UserType` 标记为必填且不允许更新（[InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)）。已有普通账号要提升为管理员，或已有管理员账号要降为普通账号时，不要把“仅修改模板中的 `UserType` 后更新栈”当作变更路径，也不能期待既有账号原地变更类型。
- 创建账号时就按最小权限确定类型：仅需访问指定数据库选择 `normal` 并配置库级授权；确需系统级管理才选择 `admin`。
- 确需变更类型时，另行创建所需类型的新账号：新账号为 `normal` 时按目标数据库重新配置 `DatabasePermissions`（该授权列表仅对普通账号生效），为 `admin` 时不叠加库级授权；随后调整应用连接和账号引用。旧账号的停用或清理属于账号治理决策，需另行确认。
- 官方资源文档未说明账号替换、权限自动迁移或旧账号下线行为；不要在模板或更新计划中假定修改 `UserType` 会触发这些效果。

## 返回值与更新

- 可用 `Fn::GetAtt` 返回 `InstanceId`、`UserName`、`UserType`。需要向下游输出实例 ID 时，读取本资源的 `InstanceId` 返回属性；官方资料未说明 `Ref` 该资源会返回什么，不要假定 `Ref` 资源逻辑 ID 等同于实例 ID，也不要用输入参数替代资源返回值。
- 官方资源表标记 `InstanceId`、`UserName`、`UserType` 为不可更新，`Password`、`DatabasePermissions` 允许更新；授权列表的生效条件见“数据库授权”一节，账号类型变更按上一节决策处理。
- 因此，模板层面的原地变更仅适用于密码与普通账号的库级授权，不适用于实例归属、用户名或账号类型。更新 `Password` 后需同步调整使用该账号的应用配置；官方文档未说明权限会随账号类型变化自动迁移。
- 本页不验证账号权限、实例状态、数据库存在性或运行时连通性。

## 官方资料

- [ALIYUN::TSDB::InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)
