# 配置 SelectDB 实例约束与生效条件

本专题适用于由栈新建 `ALIYUN::SELECTDB::DBInstance` 时的付费分支、必填字段、参数接入、条件创建与输出引用；选型判据与路由见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。事实来源为[ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)。已确定新建时，本页是常规字段决策终点：按顺序命中且无例外即停止，例外按「查证入口与停止条件」分诊。

## 付费方式与购买时长

定位顺序固定：先决定 `ChargeType`，再按分支处理，然后进入「必填字段与参数接入」，最后核对「输出与条件创建」。

| `ChargeType` | 分支动作 |
| --- | --- |
| `Postpaid`（按量付费） | 填齐 7 项无条件必填属性，按需配置白名单等可选项。省略 `Period`、`UsedTime`，不写空值、默认值或占位值。 |
| `Prepaid`（包年包月） | 在 7 项之外同时补齐 `Period`、`UsedTime`，并只按下表组合核对；不交换类型，不为通过校验虚构周期或时长。 |

`ChargeType` 官方取值仅 `Postpaid`、`Prepaid`，不套用其他产品计费别名。`Period`（string）、`UsedTime`（integer）在属性表中可选，但官方正文明确仅在 `ChargeType=Prepaid` 时生效且必填：`Postpaid` 不因“可选”补默认值，`Prepaid` 不因“可选”省略。

| `Period` | 含义 | 合法 `UsedTime` |
| --- | --- | --- |
| `Year` | 包年 | 1、2、3、5 |
| `Month` | 包月 | 1–9 |

组合取自资源正文已核实内容；与 `GetResourceType` 摘要的差异见[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)，未确认不并入，也不外推其他时长。无报错且无取值冲突时不绕读排查页。

## 必填字段与参数接入

`Type` 逐字符写 `ALIYUN::SELECTDB::DBInstance`（`SELECTDB` 全大写；产品名或 URL 中的小写 `selectdb` 不是类型名）。先处理条件必填，再核对 7 项无条件必填：`CacheSize` 为 integer，`ChargeType`、`DBInstanceClass`、`EngineVersion`、`VpcId`、`VSwitchId`、`ZoneId` 为 string。该清单只适用于本类型与常规新建模式，不外推到其他类型或部署模式。

- **绑定与命名**：由调用方传入的属性用 `Ref` 绑定对应输入参数，不误用另一模板或流程控制参数。专用参数名以调用方为准；未单独指定时按通用约定（如逻辑 ID 拼接属性原名）命名。调用方只用属性名收窄业务取值时，仍按通用命名，不让属性名变成参数名。
- **网络来源**。复用已有网络时，`VpcId`、`VSwitchId` 引用外部传入的 ID 参数。同栈创建网络时，分别用 `Ref` 引用 VPC 和交换机的资源逻辑 ID，不重复要求调用方传入新建资源的 ID。若只新建交换机，`VpcId` 仍引用已有 VPC 的参数，`VSwitchId` 引用新建交换机。始终显式指定与交换机一致的 `ZoneId`，并核对[网络与依赖](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。
- **专用标量输入**：调用方指定专用参数直接交付标量属性时，该参数就是完整值；参数 `Type` 按属性映射（如 `CacheSize` 用 `Number`），资源属性直接 `Ref` 该参数，不另设前缀参数。仅当调用方明确要求聚合对象取字段时才用 `Json` 参数，不因参数名像流程或交接名称而推断为包裹对象。
- **类型与边界**：integer 参数用 `Number`，string 用 `String`，对象或列表用 `Json`。业务限定取值在参数侧收窄，不是产品完整枚举。`CacheSize` 摘要边界为 100–4000，资料未说明单位；不自行标注 GB/GiB，也不把摘要边界固化成校验白名单。
- **必填表达**：调用方说的「必填参数」用不写 `Default` 表达，用户未传值即报错，`Default: null` 不是替代。`Required` 只是控制台前端显示开关，不影响验证；仅调用方逐参数点名时才写，否则不添加。通用语法见[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[ROS Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)。
- **凭据回显**：凭据类输入（如 `AccountPassword`）或调用方明确要求隐藏回显的输入写 `NoEcho: true`；普通标量不因类型添加。仅需要设置 `AccountPassword` 时按[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)核对密码规则；未要求密码、白名单或连接地址时不读该专题。

## 输出与条件创建

已核实创建输出为 `DBInstanceId`（实例 ID）与 `VpcConnectionString`（VPC 连接地址），实例 ID 写法如 `{"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}`。第二元素必须是本资源输出属性：不把可选输入 `ConnectionString` 与输出 `VpcConnectionString` 混用，也不把只读查询接口返回字段填入 `Fn::GetAtt`。资料未给出资源直接 `Ref` 的返回值；需要实例 ID 时用 `DBInstanceId`，不假设 `Ref` 等价，也不用输入参数替代返回值。

条件创建在 `Conditions` 声明，资源与输出挂同一条件名，避免实例未创建仍求值输出。最小局部片段（占位符，非完整模板）：`"Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<参数名>"}, "<比较值>"]}}`，再在资源与输出上各写 `"Condition": "<条件名>"`；操作数顺序按调用方约定保留。

## 查证入口与停止条件

- **常规新建**：付费分支、7 项必填、类型映射、条件与输出均命中且无例外即停止重复查证；不为复证访问外链、调用 `GetResourceType` 或 `DescribeAllDBInstanceClass`，也不因参数名、基础函数或已覆盖字段另读通用 ROS、其他产品或排查页。停止规则不取消本地交付校验或例外查证。
- **例外查证**：仅取值缺失、来源冲突、需求档位不在已核实映射、动态可售影响取值，或需要可选属性、条件约束、更新支持时，才按[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)查官方定义；动态规格用 `DescribeAllDBInstanceClass`，元数据交叉核对才调用 `GetResourceType`。调用方限定不得放宽官方约束，也不因复证改资源或产品规则。
- **临时失败**：外链或接口临时不可用时如实说明，不推翻已核实清单，也不认定接口或资源不支持；边界见排查专题。本地 JSON 解析与静态检查边界见[创建 SelectDB 实例的校验边界](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。
