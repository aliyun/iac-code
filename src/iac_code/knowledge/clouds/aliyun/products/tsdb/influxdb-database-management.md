# 创建与排查 TSDB for InfluxDB 数据库

`ALIYUN::TSDB::InfluxDBDatabase` 用于在 TSDB for InfluxDB 实例上创建时间序列数据库。本页说明建库选择、实例与授权依赖，以及常见配置故障和变更排查。返回[时间序列数据库 TSDB 产品入口](knowledge://clouds/aliyun/products/tsdb/tsdb.md)。

## 何时采用

- 已有或将要创建 TSDB for InfluxDB 实例，并希望由当前栈新建数据库时使用本资源；已有满足需求的数据库则复用经确认的库名，不要仅为传递库名重复声明创建型资源。
- 本资源负责创建，不是只读查询或既有库改名工具。需要由栈新建数据库时，不能用查询既有库的结果代替创建资源；创建资源与只读查询各自支持的返回属性应分别查其定义。
- [官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbdatabase)提示云数据库 InfluxDB® 版计划启动退市流程，并列出“2026 年 10 月 23 日时序数据库 InfluxDB® 版退市”通知。新部署或变更前应从该资源页核对最新通知、当前账号与地域的创建安排及迁移建议；不要仅凭摘录推断当前已经停服或必然仍可建库，也不臆断替代产品和存量资源处置方式。

## 依赖与建库、授权分工

- `InstanceId` 与 `DBName` 均为必填 String 属性：前者是目标 TSDB for InfluxDB 实例 ID，后者是要创建的数据库名称（[官方属性定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbdatabase#concept-c89a11a)）。
- 复用实例时，由调用方传入实例 ID，并确认实例仍存在、属于目标账号和地域且引擎匹配。同栈创建实例时，先核对 `ALIYUN::TSDB::HiTSDBInstance` 的实际 `EngineType`，再使用其 `InstanceId` 返回属性。实例别名、连接地址、订单 ID、库名和用户名都不能替代实例 ID。
- 建库与账号授权职责不同。`ALIYUN::TSDB::InfluxDBUser` 创建账号，普通账号的 `DatabasePermissions` 只配置库级访问授权，不会代替建库；模板中存在用户或授权项，不是数据库已经创建或仍存在的证据。普通账号需要访问同栈新建库时，先规划建库，再让授权项的 `DBName` 对应同一业务库名，并核对[用户专题](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)中的授权生效条件。
- 排查“账号已配置但应用仍无库可用”时，分别确认实例与引擎、数据库是否实际存在、账号授权是否符合预期，不要只检查用户资源是否创建成功。复用、同栈依赖和条件化输出见[资源关系专题](knowledge://clouds/aliyun/products/tsdb/resource-relationships.md)；运行时权限与连通性仍需另行验证。

## 常见配置故障排查

### 必填输入或属性绑定异常

- `InstanceId`、`DBName` 是本资源顶层属性，不要套用 `InfluxDBUser.DatabasePermissions` 列表项的结构，也不要把授权项的校验结果当作建库结果。
- 由参数传入时，分别核对两个 String 参数、资源属性上的 `Ref` 目标及下游引用：实例 ID 只绑定 `InstanceId`，业务库名只绑定 `DBName`，两者不能交叉绑定或共用同一参数，也不能误接流程开关、用户名或权限值。下游普通账号授权项的 `DBName` 应对应同一业务库名；不要把字符串库名声明为 Number、Json。
- 创建失败时，先检查两个必填属性是否齐全、类型和引用是否正确，再检查目标实例是否存在及引擎是否匹配。JSON 能解析或参数有值，都不能证明资源属性绑定正确。

### 库名校验失败

- `DBName` 长度不超过 64 个字符，必须以小写英文字母开头，以小写英文字母或数字结尾，可包含小写英文字母、数字和下划线 `_`。完整定义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbdatabase#concept-c89a11a)为准。
- 合法示例：`app_metrics`、`metrics_2026`、`a`。非法示例：`2app` 以数字开头，`_app_metrics` 以下划线开头，`AppMetrics` 含大写字母，`app-metrics` 含连字符，`app_` 以下划线结尾；超过 64 个字符也不符合约束。这些示例仅说明已核实规则，不是额外枚举或白名单。
- 名称报错时依次核对长度、首字符、尾字符和中间字符，不要只检查是否包含下划线，也不要臆测官方资料未列出的错误码。

### 改名或更换实例未按预期生效

- 官方属性表将 `InstanceId` 和 `DBName` 都标记为不允许更新。修改模板中的 `DBName` 不能视为对既有库原地改名，修改 `InstanceId` 也不能视为把既有库原地迁到另一实例。
- 想给既有库改名或调整实例归属时，不要按原地更新设计。先查当前官方资源更新、替换与删除策略，再分别规划新库、数据迁移、应用连接切换和旧库清理；属性表本身不能证明替换一定发生，也不能证明旧库或数据会自动保留、迁移或删除。

### 输出或下游引用异常

- 本资源支持通过 `Fn::GetAtt` 返回 `InstanceId` 与 `DBName`。需要读取建库资源实际返回的实例 ID 时，对该资源使用 `Fn::GetAtt` 读取 `InstanceId`；不要把 `Ref` 资源逻辑 ID 或直接 `Ref` 实例 ID 输入参数当作等价替代。库名输出同理读取 `DBName`，不要借用连接地址、用户名或账号类型。
- 官方资料未说明 `Ref` 本资源的返回值，不要自行假定它等同于 `InstanceId` 或 `DBName`。输出异常时直接核对 `Fn::GetAtt` 的资源目标与属性名；JSON 解析成功只能证明语法可解析，不能替代输出表达式核对。
- 这两个返回属性属于本创建资源，不能推广为任意只读查询也支持同样的输出；只读查询得到的库名也不能代替本创建资源。
- 数据库只在特定条件下创建时，引用它的下游资源和对应输出应与创建分支保持一致，避免在未创建分支读取返回属性；条件变化不改变命名和不可更新约束。

## 官方定义核对

- 资源用途、必填属性、命名约束、更新边界和 `Fn::GetAtt` 返回属性以[官方 ROS 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbdatabase#concept-c89a11a)为依据；摘录不完整或需核对当前定义时，查 ROS 资源目录或 `GetResourceType`。底层产品 API 元数据不能替代 ROS 资源定义，截断描述和常见示例也不能当成完整约束。
- 官方页面、网络或元数据查询暂时不可用，不等于资源、属性或返回值不受支持；应换用可访问的官方 ROS 资料交叉核对，仍无法确认的错误码、替换行为或属性约束保持待查，不要猜写。

## 官方资料

- [ALIYUN::TSDB::InfluxDBDatabase ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbdatabase#concept-c89a11a)
