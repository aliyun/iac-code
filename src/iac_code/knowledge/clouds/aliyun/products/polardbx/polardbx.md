# 云原生分布式数据库 PolarDB-X（DRDS）产品入口

云原生数据库 PolarDB 分布式版（简称 PolarDB-X）是阿里云面向高吞吐、大存储、低延时、易扩展和超高可用需求研发的云原生分布式数据库（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。本入口覆盖官方摘要已核实的 PolarDB-X 1.0（DRDS）数据库对象资源：`ALIYUN::DRDS::DrdsDB` 在已有实例上创建数据库，`DATASOURCE::DRDS::DrdsDB` 按库名只读查询既有数据库。透明分布式、默认主键拆分、标准版原地升级企业版、集中式/分布式一体化、HTAP 和高可用属于产品/实例层能力，不是 DrdsDB 建库参数，也不是追加数据源查询的理由；进入建库或查询前先按[产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)排除该层需求。DRDS 是 PolarDB-X 1.0 在 ROS 类型名中的标识；本产品知识固定在 `products/polardbx/`，不要按类型前缀读 `products/drds/`。

## 核心选型与必要前提

| 需求 | 结论 | 关键前提 |
| --- | --- | --- |
| 仅评估、选择或升级产品/实例形态 | 暂不声明 DrdsDB 资源 | 先在产品/实例层决策，见[产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md) |
| 在已有实例上创建数据库（含创建时配置） | `ALIYUN::DRDS::DrdsDB` | 目标实例已存在，传入 `DrdsInstanceId`；资源不创建实例 |
| 已建库后想改拆分方式、挂载实例、存储类型、库名、编码、账号或密码 | 不能靠原地更新建库资源属性完成 | 官方属性表 10 个属性允许更新均为“否”，先按[数据库配置变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)判定替代路径 |
| 只读查询既有数据库属性 | `DATASOURCE::DRDS::DrdsDB` | 数据库已存在，传入 `DrdsDatabaseName`；资源没有实例 ID 属性 |
| 本栈创建后确需读取库属性 | 先创建，再按同一库名查询并建立依赖 | 创建资源没有 `Fn::GetAtt` 返回属性，见[数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md) |

## 按决策先后查阅

先抽取调用方的资源类型、资源逻辑 ID、生命周期、字段、输出与参数约束；其逐项写明的内容就是执行依据。要素完整时走直达路径：调用方写明的资源类型、逻辑 ID、输出表达式、条件与参数元数据逐项照写，不改用另一类资源，也不改写成另一种有效表达式；新建/配置且不能只查询用 `ALIYUN::DRDS::DrdsDB`，只读既有库用 `DATASOURCE::DRDS::DrdsDB`，无属性需求时输出直接 `Ref` 资源逻辑 ID。本地结论够用立即写模板并回读。

1. **先判层**：需求属于产品/实例形态选择（透明分布式、标准版原地升级企业版、实例版本/规格、高可用形态）时，读[产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)并在该层决策，未完成前不填 DrdsDB 参数；已明确是既有实例上的数据库对象操作时跳过该页，仅进入第2步的复用或新建判断。
2. **再选资源**：复用既有库且只读属性用 `DATASOURCE::DRDS::DrdsDB`；数据库生命周期由本栈管理，或调用方明确要求创建/创建时配置且不能只查询时，用 `ALIYUN::DRDS::DrdsDB`。调用方已给出该结论时不改用另一类资源。已确定为只读既有库且仅需字段、枚举或返回属性时，只读[PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，不要再读产品形态、拆分或操作专题。
3. **变更诉求先判可行性**：调用方想靠改模板更新栈调整既有库配置（拆分、挂载实例、存储、库名、编码、账号或密码）时，读[数据库配置变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)；命中不允许更新的属性先决定替代路径，不直接提交属性更新。
4. **再定字段与类型**：字段名、参数类型、枚举、列表长度或返回属性不明时，读[PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；该页是已核对的官方资源定义摘录，清单与调用方一致时不再访问官方链接或 `GetResourceType`，确需检索的范围与工具见查阅顺序专题。
5. **仅建库且拆分方式未定时读拆分专题**：要判断大表分库分表还是汇聚多个既有 RDS 库，或检查水平/垂直专属字段是否误配时，读[PolarDB-X 数据库拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；调用方已逐项指定属性与取值时直接按清单绑定。
6. **再定创建后查询与输出**：创建资源不提供 `Fn::GetAtt` 返回属性；输出引用资源自身时直接 `Ref` 资源逻辑 ID。仅当调用方要求输出库属性或下游资源确需属性时，才在同一库名上先创建、再追加 `DATASOURCE::DRDS::DrdsDB` 并建立依赖；无属性需求时不默认追加查询资源。
7. **最后核对参数表达**：仅在绑定、命名、无默认值、`NoEcho`、`AllowedValues` 不明或出现输入/输出错误时，读[PolarDB-X 数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)；调用方已逐项写明时按约定执行并回读，不为确认通用模板写法读取 ROS 专题。
8. **在线资料只补缺口**：能力页已核实的字段、枚举与返回属性不重复在线检索；仅结论缺失、冲突或需核对目标环境 schema 时访问官方资源定义或 `GetResourceType`，失败处理与完整查阅顺序见[PolarDB-X 知识查阅顺序与离线重试决策](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。

## 关键边界

- `DrdsInstanceId` 是 PolarDB-X/DRDS 实例 ID，`DrdsDatabaseName` 是数据库名，底层 RDS 实例 ID 是 `RdsInstance`/`InstDbName` 的输入对象；三类标识不能互相替代。
- `ALIYUN::DRDS::DrdsDB` 必填输入仅 `DrdsInstanceId`（String），目标实例必须已存在；其余字段、枚举、数量上限与返回值边界见[PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- `DATASOURCE::DRDS::DrdsDB` 按库名只读查询；输入、枚举与返回属性清单见[PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。输出库属性时用 `Fn::GetAtt` 读取返回属性，不用输入参数替代，也不要按 API/SDK 参数推断并添加实例 ID 等字段。
- 既有库配置变更不能靠原地更新建库资源属性完成，先读[数据库配置变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。
- 两个 DrdsDB 资源都不管理实例、账号、网络或底层存储的完整生命周期；相关前提由既有资源或调用方满足。
- 本入口仅支撑产品选型、模板设计与离线结构判断，不表示实例库存、账号权限、部署可行性或运行时健康已经验证。

资料入口：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/) · [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) · [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

通用 ROS 模板结构与参数语法缺口不在本产品专题内；先按[PolarDB-X 知识查阅顺序与离线重试决策](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)确认是否确需外部资料，再按调用方指定资料或官方 ROS 文档核对，不在本产品入口复制通用模板清单。
