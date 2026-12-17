# 规划并创建 SelectDB 实例

新建并管理单个 SelectDB 实例时使用 `ALIYUN::SELECTDB::DBInstance`，选型判据与专题路由见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。本页只维护字段与绑定细则，常规新建读完本页即可落模板：条件创建、输出引用、参数命名与类型映射的最小写法都在本页。通用技能或流程要求先读通用模板页时按要求读；本页仍是本产品依据，不据通用页重新推导或改写调用方约束，要求的回读与校验照常执行。报错与取值来源差异见[排查专题](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)，密码、白名单与连接地址输入见[访问专题](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。

## 必填字段（已核实）

`Type` 逐字符写 `ALIYUN::SELECTDB::DBInstance`（`SELECTDB` 全大写，产品名或 URL 中的小写 `selectdb` 不是合法类型名）。必填属性完整清单就是以下 7 项，无其他必填项：`CacheSize` 为 integer，`ChargeType`、`DBInstanceClass`、`EngineVersion`、`VpcId`、`VSwitchId`、`ZoneId` 为 string。清单与创建输出已按[ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)核实，只适用于本类型与常规新建模式，不外推到其他类型或部署模式。

本页清单即“按资源定义补齐必填属性或输出”的核对结果。调用方特有的名称（逻辑 ID、条件名、参数名、业务取值）是调用方约定而非产品事实；调用方限定的取值按其值写入，不为来源差异改写，也不放宽官方约束，可售性按入口判据核对。缺失、冲突、动态可售或需要可选属性、条件约束、更新支持时，按排查专题「取值来源差异与查证」查官方定义。

## 输入绑定与参数约束

逻辑 ID、参数命名与字段集合判据只在本节给出，其他页引用不重述。

- **逻辑 ID**：调用方指定的逻辑 ID、参数名、绑定、引用表达式、操作数顺序、条件名与输出名原样保留。逻辑 ID 是调用方绑定给“由栈新建或配置、不能只查询”那个资源的名称；在「<名称> 对应 <产品> 的 <资源>」句式中取句首主语 <名称>，资源名词本身只用来确定 ROS 类型，不自动作逻辑 ID，也不用类型尾段替代。<名称> 形似业务动作、流水线阶段、条件名、参数名或输出名时仍原样用作 `Resources` 键、参数前缀与 `Fn::GetAtt` 第一元素，不重新解释为输出字段或场景描述；仅调用方未指名、需自拟时才避免业务场景名与输出名。
- **命名与类型**：要求外部输入逐项绑定时，每个必填属性绑定本实例的无默认值参数；未单独命名的参数用「逻辑 ID＋属性原名」，跟随实际逻辑 ID。参数 `Type` 按属性类型映射：integer 用 `Number`、string 用 `String`、对象或列表用 `Json`；调用方限定的取值写该参数 `AllowedValues`（模板侧收窄，不是产品完整枚举），即使只允许单一业务取值也仍定义无默认值参数并用 `AllowedValues` 收窄；属性用 `Ref` 引用参数，不把取值写成属性字面量，也不套用另一产品的同名参数规则。
- **字段集合**：「必填参数」由不写 `Default` 表达（`Default: null` 不是替代），未传值且无默认值会报错；`Required` 只影响控制台显示，不影响验证。调用方未要求时不加 `Required: true`、`Description`、`Label`、`AssociationProperty`、`AssociationPropertyMetadata`，也不加未要求的依赖、元数据或策略；要求时只写在对应参数或输出定义内并只填指定字段与值。跨产品通用建议（“参数必须加 AssociationProperty”“输出必须定义 Label”“选填参数设 Default: null”等）与调用方明确约束冲突时按调用方执行。语法见[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[ROS Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)。
- **隐藏回显**：凭据类或要求隐藏回显的 `Json` 输入写 `NoEcho: true`（密码规则见[访问专题](knowledge://clouds/aliyun/products/selectdb/configure-access.md)）。

## 付费方式与购买时长

`Period`（string，`Year` 或 `Month`）与 `UsedTime`（integer）是条件必填字段，何时必填按入口的付费判据；两者须同时提供并符合下表的 `Prepaid` 合法组合，不要交换类型，也不为通过校验虚构周期或时长。`ChargeType` 官方取值只有 `Postpaid` 与 `Prepaid`，不套用其他产品计费别名（[ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)）。

| `Period` | 含义 | 合法 `UsedTime` |
| --- | --- | --- |
| `Year` | 包年 | 1、2、3、5 |
| `Month` | 包月 | 1–9 |

## 规格、缓存与引擎版本

- **规格**：`DBInstanceClass` 常见示例 `selectdb.g.xlarge` 4 核 16GB、`selectdb.g.2xlarge` 8 核 32GB、`selectdb.g.4xlarge` 16 核 64GB；完整清单与可售性调用 `DescribeAllDBInstanceClass` 查证，不凭记忆构造，示例不代表目标地域、可用区与版本可售。
- **缓存**：`CacheSize`（integer）摘要边界 100–4000，资料未说明单位，不要自行标注 GB、GiB。
- **版本**：`EngineVersion` 必填 string，摘要称默认 `4.1` 但不免除显式赋值；可用版本以官方定义与可售性为准，不固化白名单（来源差异见排查专题）。

## 网络与依赖

复用已有网络时提供 `VpcId`、`VSwitchId`、`ZoneId` 并核对真实关系：交换机属于目标 VPC、其可用区与 `ZoneId` 一致；字符串非空或模板可解析不证明云端关系正确，网络匹配也不保证可售。同栈创建网络时声明实际使用的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 等资源并用 `Ref` 传标识，引用形成隐式依赖且被引用资源必须已声明，约束按各自官方 schema；`ZoneId` 仍须显式提供，已有可用网络时不为引用形式重复创建。

## 创建输出与条件创建

已核实创建输出为 `DBInstanceId`（实例 ID）与 `VpcConnectionString`（VPC 连接地址），写法如 `{"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}`。第二元素必须是本资源支持的输出属性：不要把可选输入 `ConnectionString` 与输出 `VpcConnectionString` 混用，也不要把只读查询接口的返回字段填入 `Fn::GetAtt`。资料未给出直接 `Ref` 的返回值，需要实例 ID 时用 `DBInstanceId`，不假设 `Ref` 等价，也不用输入参数替代资源返回值。

条件创建在 `Conditions` 声明条件，资源与输出挂同一条件名，避免实例未创建仍求值输出。最小局部片段（占位符，非完整模板）：`"Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<参数名>"}, "<比较值>"]}}`，再在资源与输出上各写 `"Condition": "<条件名>"`；操作数顺序按调用方约定保留，不据示例顺序改写。

## 可选治理

`Engine` 默认 `selectdb`，只在需要显式固定时设置；`ResourceGroupId` 需确认资源组与权限；`DBInstanceDescription` 用于备注；`Tags` 为对象列表，整体长度 1–20，每项 `Key` 必填、`Value` 可选。未明确要求时不补可选默认值。

## 落模板自检

写入或转写后逐项回读，以回读结果而非草稿或答复自述为准：

1. **资源与属性**：`Type` 逐字符（含大小写）正确，7 项必填属性齐备且每项绑本实例输入，而非另一资源、另一模板或流程控制参数。
2. **输入参数与输出引用**：按「输入绑定与参数约束」核对逻辑 ID、参数前缀、类型映射、必填表达与字段集合；`Fn::GetAtt` 第一元素是实例逻辑 ID，第二元素按「创建输出与条件创建」核对，不用输入参数或只读查询字段替代返回值。
3. **条件分支**：条件在 `Conditions` 声明，资源与输出挂同一条件名，函数与操作数顺序按调用方约定。

输入、类型或输出报错不要先改网络或计费；自检通过仍报错再按[排查专题](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)分诊。本地 JSON 解析与静态检查不等同 ROS `ValidateTemplate`，也不证明网络关系、规格库存、权限、配额、部署结果或连接正常。
