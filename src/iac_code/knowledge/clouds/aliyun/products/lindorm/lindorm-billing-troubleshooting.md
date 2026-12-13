# Lindorm 实例计费与配置排查

返回主入口：[云原生多模数据库 Lindorm](knowledge://clouds/aliyun/products/lindorm/lindorm.md)。本页针对用 ROS 模板（`ALIYUN::Lindorm::Instance`）创建 Lindorm 实例时的常见校验/创建失败，给出计费方式条件联动的取值、排查步骤与修正方法。条件取值以[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance)为准。

## 何时使用本页

- 包年包月模板在校验或创建时报购买时长（`Period`）缺失或取值不合法。
- 按量付费实例沿用包年包月的文件引擎节点数（`FilestoreNum`），创建失败或校验不通过。
- 切换付费类型后计费行为与预期不符，或 `InstanceChargeType` 取值不合法。
- 模板校验报输入参数、资源与属性或输出引用问题，`Fn::GetAtt` 报输出属性不存在，参数类型与属性类型不匹配，或参数名与属性名混淆导致引用链不符。
- 模板校验报资源类型无法识别或“资源与属性”不合法：`Type` 字符串凭记忆手写、分隔符或前缀写错。

## 计费方式的条件联动（核心决策）

`InstanceChargeType` 取 `PREPAY`（包年包月）或 `POSTPAY`（按量付费，默认）。官方 schema 还接受 `PrePaid`/`PostPaid` 等别名写法，完整别名见官方文档；语义只有这两种。`PeriodUnit` 取 `Month`（按月）或 `Year`（按年），schema 亦接受小写 `month`/`year`。以下两组条件都随 `InstanceChargeType` 变化：

| 条件 | PREPAY（包年包月） | POSTPAY（按量付费） |
| --- | --- | --- |
| `Period`（购买时长） | 可用且**必须传入**；随 `PeriodUnit` 取值：`Month` 时 1~9，`Year` 时 1~3 | 不适用（官方仅在 PREPAY 下定义该参数） |
| `FilestoreNum`（文件引擎节点数） | 0~60 | 0~8，超出上限即不合法 |

- 包年包月漏填 `Period`，或 `Period` 与 `PeriodUnit` 的组合超出上表范围，模板校验或实例创建会失败。
- 按量付费下 `FilestoreNum` 超过 8 即不合法；从包年包月切到按量付费时，沿用原节点数（如 12、60）是典型失败原因。
- **切换付费类型时必须同步复核这两组条件**：改 `InstanceChargeType` 的同时检查 `Period`/`PeriodUnit` 与 `FilestoreNum`，而不是只改计费属性。切到 `POSTPAY` 后不再依赖 `Period`；切到 `PREPAY` 则必须补齐合法的 `Period`/`PeriodUnit` 组合。
- schema 陷阱：`GetResourceType` 返回的扁平约束不表达跨属性条件——`Period` 的 AllowedValues 含 1~9、12、24、36，`FilestoreNum` 的 Range 为 0~60，均未体现上表联动。通过扁平范围检查不代表组合合法，组合合法性以官方文档的条件描述为准。
- 其他引擎节点数（如 `TsdbNum`）的官方描述也称取值依赖付费类型（官方描述中的 `PayType` 是 API 措辞，名称对照见下文「资料查询顺序与工具选择」），但分档细节在摘录中被截断，使用前核对官方文档，不要套用 `FilestoreNum` 的分档。

## 排查步骤（症状 → 定位 → 修正）

1. **报“资源与属性”问题或资源类型无法识别——先逐字符核对 `Type`**：ROS 资源类型名是三段式、以双冒号分隔。新建 Lindorm 实例必须写作 `ALIYUN::Lindorm::Instance`，只读查询写作 `DATASOURCE::Lindorm::Instances`。单冒号写法（如 `ALIYUN:Lindorm:Instance`）、缺段或大小写不符都不是合法类型名；这类字符串不影响 JSON 语法与参数类型检查，但 ROS 无法识别资源类型，校验会报资源与属性问题，并使该资源上的 `Fn::GetAtt` 输出连带无法解析。修正方法：从[主入口](knowledge://clouds/aliyun/products/lindorm/lindorm.md)的资源表或[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance)逐字符复制类型名，不要凭记忆重打、缩写或按产品名拼接；创建资源前缀 `ALIYUN::` 与数据源前缀 `DATASOURCE::` 不能互换（用途区别见主入口）。回读时先把每个资源的 `Type` 与官方写法逐字符比对，再查属性绑定与输出引用。
2. **报 `Period` 缺失或取值不合法**：确认 `InstanceChargeType` 为 `PREPAY` 后，检查是否漏填 `Period`，以及 `Period` 与 `PeriodUnit` 的组合是否在 1~9（月）/ 1~3（年）内；补齐或修正组合。
3. **按量付费下文件引擎节点数报错**：检查 `FilestoreNum` 是否大于 8；降到 0~8，或改用 `PREPAY` 并同时补齐 `Period`/`PeriodUnit`。
4. **计费取值不合法或与预期不符**：逐个属性核对显式绑定——`InstanceChargeType` 的 `Ref` 必须指向取值为计费枚举（`PREPAY`/`POSTPAY` 或官方别名）的业务参数；若误指向用于 `Conditions` 的启停/交付开关参数（其取值不是计费枚举），JSON 解析仍会通过，但部署取值错误。同时核对参数命名与下游引用，确认没有把另一用途或另一资源的输入当作本属性取值。
5. **切换付费类型后的复核清单**：`InstanceChargeType`、`Period`、`PeriodUnit`、`FilestoreNum`，以及其他随计费分档的引擎节点数（以官方文档为准）。
6. **类型或输出错误**：模板参数类型按[主入口](knowledge://clouds/aliyun/products/lindorm/lindorm.md)「新建实例」的属性类型对照选择，不要凭属性名猜测类型；调用方限定的取值用 `AllowedValues` 表达，这只是业务约束，不构成产品完整枚举。`Fn::GetAtt` 的属性必须属于该资源官方输出列表——实例仅 `AuthInfos`、`InstanceId`、`JdbcUrlList`，`InstanceIds`/`Instances` 属于 `DATASOURCE::Lindorm::Instances`（见[主入口](knowledge://clouds/aliyun/products/lindorm/lindorm.md)），不能在实例资源上引用。输出实例 ID 应读取实例资源的 `InstanceId` 返回值，不用输入参数替代，也不得把数据源的过滤输入（`InstanceIds`、`QueryStr`）误用作实例属性。
7. **校验报输入参数或输出引用问题时的首要检查——参数命名与引用链**（报资源与属性问题时先按第 1 步核对类型名，再查引用链）：`Ref` 解析的是 `Parameters` 中声明的参数名，不是资源属性名，二者属于不同命名空间（如属性 `InstanceChargeType` 的 `Ref` 只能指向已声明的参数名）。调用方对未逐个指定的参数另有命名约定时，须按约定生成参数名，并让每个属性的 `Ref` 指向改名后的参数，不要因参数名与属性名“看起来相同”而省略命名转换。命名不符时 JSON 解析与本地类型检查仍会通过，但交付校验会报输入参数问题，并可能沿引用链连带报资源与属性、输出引用问题。修正顺序：先按调用方约定核对全部参数名，再逐属性核对 `Ref` 目标，最后核对 `Outputs` 的 `Fn::GetAtt` 链。其次核对参数定义与 `Outputs` 是否含调用方未要求的附加字段（如 `Description`、`Label`、`Required`）；调用方限定字段范围时只保留明确要求的键，不自行添加说明性元数据。必填输入靠**不设置 `Default`** 表达：无默认值的参数在创建栈时必须传值，否则 ROS 报错；`Required` 字段仅影响控制台前端展示，不参与参数校验（见[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），不要以为加上 `Required: true` 就实现了必填，也不要在调用方未要求时额外添加它——复核必填性时逐个确认参数确实没有 `Default`。输出实例 ID 仍经 `Fn::GetAtt` 取实例 `InstanceId`，不用输入参数替代。

## 资料查询顺序与工具选择

- 核对 ROS 模板的属性、类型与输出时，先读[主入口](knowledge://clouds/aliyun/products/lindorm/lindorm.md)与本专题：两处已核对的取值（含主入口的属性类型对照）可直接使用，不必再联网抓取官方文档复核；仅模板实际需要的取值或约束未覆盖、被截断或存疑时才查[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance)。`GetResourceType` 的扁平约束不表达跨属性条件（见上文），组合合法性以 ROS 资源文档的条件描述为准。
- 只有需要确认 API 行为时才查 OpenAPI：Lindorm 的 OpenAPI 产品码是 `hitsdb`、版本 `2020-06-15`，创建实例的动作名是 `CreateLindormInstance`（见[官方 API 文档](https://help.aliyun.com/zh/lindorm/developer-reference/api-hitsdb-2020-06-15-createlindorminstance)）。按产品名 `lindorm` 查 API 元数据会报“无有效 API 版本”，按 ROS 类型名猜动作名 `CreateInstance` 也查不到，须显式给出产品码与版本。
- API 参数名与类型和 ROS 属性不同，不能混用：API `PayType` 对应 ROS `InstanceChargeType`、`PricingCycle` 对应 `PeriodUnit`、`Duration` 对应 `Period`、`VPCId` 对应 `VpcId`、`InstanceAlias` 对应 `InstanceName`；API 的 `InstanceStorage`、`Duration` 是字符串，而 ROS 属性 `InstanceStorage`、`Period` 是 Integer。ROS 模板以 ROS 资源文档为准，不得凭 API/SDK 文档反推 ROS 属性名或参数类型。
- 失败按类型分别处理：文档抓取报域名解析失败等网络不可达错误时，不要反复重试抓取，直接使用主入口与本页已核对的取值，未覆盖字段按存疑处理（回退方式见[主入口](knowledge://clouds/aliyun/products/lindorm/lindorm.md)末尾的查询指引）；API 元数据查询提示服务临时不可用（temporarily unavailable）时，短暂等待后原样重试同一查询一次，仍失败则如实报告临时失败，不要改查别的产品码或动作名来“绕过”。
- 无论哪类失败，都不据一次失败断言产品不支持该能力，也不推断缺失约束；未覆盖的细节保留官方链接作为查询入口。

## 最短局部片段

包年包月开通文件引擎的 `Properties` 局部示意（占位取值须按业务替换，完整属性见官方文档）：

```json
"InstanceChargeType": "PREPAY",
"PeriodUnit": "Month",
"Period": 1,
"FilestoreNum": 12
```

同样配置切到按量付费时：`InstanceChargeType` 改为 `POSTPAY`，不再传 `Period`，且 `FilestoreNum` 须降到 0~8（例如 8），否则不合法。

## 官方资料

- 条件取值与属性定义：[ALIYUN::Lindorm::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance)（`Period`、`PeriodUnit`、`FilestoreNum`、`InstanceChargeType` 的条件描述）。
- 创建与查询资源的输出差异、查询过滤条件：见[主入口](knowledge://clouds/aliyun/products/lindorm/lindorm.md)及其链接的官方数据源文档。
- OpenAPI 产品码、版本、创建动作与 API 参数定义：[CreateLindormInstance（hitsdb/2020-06-15）](https://help.aliyun.com/zh/lindorm/developer-reference/api-hitsdb-2020-06-15-createlindorminstance)。
