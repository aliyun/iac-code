# 规划并创建 SelectDB 实例

新建并管理单个 SelectDB 实例时使用 `ALIYUN::SELECTDB::DBInstance`，选型判据与专题路由见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。本页维护字段约束、取值决策与生效条件，条件创建、输出引用与类型映射的最小写法都在本页。报错与取值来源差异见[排查专题](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)，密码、白名单与连接地址输入见[访问专题](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。

## 必填字段（已核实）

`Type` 逐字符写 `ALIYUN::SELECTDB::DBInstance`（`SELECTDB` 全大写，产品名或 URL 中的小写 `selectdb` 不是合法类型名）。无条件必填属性就是以下 7 项（`ChargeType` 取 `Prepaid` 时另有条件必填项，见本页「付费方式与购买时长」）：`CacheSize` 为 integer，`ChargeType`、`DBInstanceClass`、`EngineVersion`、`VpcId`、`VSwitchId`、`ZoneId` 为 string。清单与创建输出已按[ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)核实，只适用于本类型与常规新建模式，不外推到其他类型或部署模式。

常规新建据本页已核实清单与类型映射即可定值。只有取值缺失、来源冲突、需求档位不在已核实映射内、动态可售性影响取值，或需要可选属性、条件约束、更新支持时，才按排查专题「取值来源差异与查证」查官方定义；调用方限定的取值不得放宽官方约束。接口临时不可用不使本页已核实清单失效。

## 属性取值与参数接入

- **绑定本实例输入**：每个必填属性用 `Ref` 引用本实例的输入参数，不误用另一资源、另一模板或流程控制参数的输入，不把取值写成属性字面量，也不套用另一产品的同名参数规则。
- **类型映射**：参数 `Type` 按属性类型对应——`CacheSize`（integer）用 `Number`，`ChargeType`、`DBInstanceClass`、`EngineVersion`、`VpcId`、`VSwitchId`、`ZoneId`（string）用 `String`，对象或列表属性用 `Json`。业务限定的取值在参数侧收窄，不是产品完整枚举；`ChargeType` 的官方取值见「付费方式与购买时长」。
- **必填表达**：必填属性由不写 `Default` 的参数表达（`Default: null` 不是替代），未传值且无默认值会报错；`Required` 只影响控制台显示，不影响验证。参数与资源的通用语法见[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[ROS Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)。
- **凭据回显**：凭据类输入（如 `AccountPassword`）或要求隐藏回显的输入写 `NoEcho: true`。仅在需要设置 `AccountPassword` 时按[访问专题](knowledge://clouds/aliyun/products/selectdb/configure-access.md)核对密码规则；未要求密码、白名单或连接地址等可选访问属性时不读该专题。

## 付费方式与购买时长

`Period`（string，`Year` 或 `Month`）与 `UsedTime`（integer）是条件必填字段，何时必填按入口的付费判据；两者须同时提供并符合下表的 `Prepaid` 合法组合，不要交换类型，也不为通过校验虚构周期或时长。`ChargeType` 官方取值只有 `Postpaid` 与 `Prepaid`，不套用其他产品计费别名（[ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)）。

| `Period` | 含义 | 合法 `UsedTime` |
| --- | --- | --- |
| `Year` | 包年 | 1、2、3、5 |
| `Month` | 包月 | 1–9 |

上表取自资源定义页摘录，是常见示例而非完整枚举或校验白名单；与 `GetResourceType` 摘要的差异见[排查专题](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)，未确认前不扩充本表。

## 规格、缓存与引擎版本

- **按计算需求定规格**：先把需求写成核数与内存，再按[ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)已核实的固定档位整档取 `DBInstanceClass`：`selectdb.g.xlarge`＝4 核 16GB、`selectdb.g.2xlarge`＝8 核 32GB、`selectdb.g.4xlarge`＝16 核 64GB（常见示例，不是完整枚举或校验白名单）。需求的核数与内存同时命中同一档位才取该档位串。计算资源只由规格串表达，资源定义没有单独的核数或内存属性，两者按档固定捆绑，不能拆开自定义或按比例插值；不按 `xlarge`、`2xlarge` 的字面倍数猜容量，也不自造 `selectdb.g.8xlarge` 这类定义中未出现的规格串。
- **规格核对步骤**：需求核数与内存不能同时命中上述档位时不外推、不用相邻档位冒充，也不改写捆绑比例；调用 [`DescribeAllDBInstanceClass`（获取所有实例规格信息）](https://help.aliyun.com/zh/selectdb/api-selectdb-2023-05-22-describealldbinstanceclass) 查完整清单并对照资源定义核对档位写法，查不到匹配档位就保留未确认并回到需求侧确认。映射只说明核数与内存配比，不代表价格、性能或当前可售。查询临时失败的处理边界见[排查专题](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)。
- **可售性核对时点**：可售性是部署取值时的核对项，不是写模板的前置条件。可用区、引擎版本或规格由调用方以参数传入、模板阶段没有具体取值时，不查可售也不为此调用接口或臆造取值，由调用方在确定部署取值前核对目标地域、可用区与引擎版本下该档位可售；调用方已给定具体档位与可用区并要确认可售时，按排查专题查证后再定值。两种情况都不把模板可解析当作可售证明。
- **规格生效条件**：`DBInstanceClass` 是创建时输入，官方属性表「允许更新」为否，改模板里的规格再更新资源栈不是受支持的变更途径；既有实例计算容量不足时按[迁移专题](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)分诊产品侧变更途径或新建目标规格实例加迁移，不在原栈改规格或开启替换更新。
- **缓存**：`CacheSize`（integer）摘要边界 100–4000，资料未说明单位，不要自行标注 GB、GiB。
- **版本**：`EngineVersion` 必填 string，摘要称默认 `4.1` 但不免除显式赋值；可用版本以官方定义与可售性为准，不固化白名单（来源差异见排查专题）。

## 网络与依赖

复用已有网络时提供 `VpcId`、`VSwitchId`、`ZoneId` 并核对真实关系：交换机属于目标 VPC、其可用区与 `ZoneId` 一致；字符串非空或模板可解析不证明云端关系正确，网络匹配也不保证可售。同栈创建网络时声明实际使用的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 等资源并用 `Ref` 传标识，引用形成隐式依赖且被引用资源必须已声明，约束按各自官方 schema；`ZoneId` 仍须显式提供，已有可用网络时不为引用形式重复创建。

## 创建输出与条件创建

已核实创建输出为 `DBInstanceId`（实例 ID）与 `VpcConnectionString`（VPC 连接地址），写法如 `{"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}`。第二元素必须是本资源支持的输出属性：不要把可选输入 `ConnectionString` 与输出 `VpcConnectionString` 混用，也不要把只读查询接口的返回字段填入 `Fn::GetAtt`。资料未给出直接 `Ref` 的返回值，需要实例 ID 时用 `DBInstanceId`，不假设 `Ref` 等价，也不用输入参数替代资源返回值。

条件创建在 `Conditions` 声明条件，资源与输出挂同一条件名，避免实例未创建仍求值输出。最小局部片段（占位符，非完整模板）：`"Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<参数名>"}, "<比较值>"]}}`，再在资源与输出上各写 `"Condition": "<条件名>"`；操作数顺序按调用方约定保留，不据示例顺序改写。

## 可选治理

`Engine` 默认 `selectdb`，只在需要显式固定时设置；`ResourceGroupId` 需确认资源组与权限；`DBInstanceDescription` 用于备注；`Tags` 为对象列表，整体长度 1–20，每项 `Key` 必填、`Value` 可选。未明确要求时不补可选默认值。

## 校验边界

本地 JSON 解析与静态检查不等同 ROS `ValidateTemplate`，也不证明网络归属、规格可售、权限、配额、部署结果或连接正常。输入、类型或输出报错先按本页字段约束与「创建输出与条件创建」核对，不要先改网络或计费；核对无误仍报错再按[排查专题](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)分诊。
