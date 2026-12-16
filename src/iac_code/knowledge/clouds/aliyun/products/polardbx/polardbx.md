# 云原生分布式数据库 PolarDB-X（DRDS）产品入口

云原生数据库 PolarDB 分布式版（简称 PolarDB-X）是阿里云面向高吞吐、大存储、低延时、易扩展和超高可用需求研发的云原生分布式数据库（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。本入口覆盖官方摘要已核实的 PolarDB-X 1.0（DRDS）数据库对象资源：`ALIYUN::DRDS::DrdsDB` 在已有实例上创建数据库，`DATASOURCE::DRDS::DrdsDB` 按库名只读查询既有数据库。透明分布式、默认主键拆分、标准版原地升级企业版、集中式/分布式一体化、HTAP 和高可用属于产品/实例层能力，不是 DrdsDB 建库参数，也不是追加数据源查询的理由；进入建库或查询前先按[产品形态前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)排除该层需求。DRDS 是 PolarDB-X 1.0 在 ROS 类型名中的标识；本产品知识固定在 `products/polardbx/`，不要按类型前缀读 `products/drds/`。

## 核心选型与必要前提

| 需求 | 结论 | 关键前提 |
| --- | --- | --- |
| 仅评估、选择或升级产品/实例形态 | 暂不声明 DrdsDB 资源 | 先在产品/实例层决策，见[产品形态前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md) |
| 在已有实例上创建数据库（含创建时配置） | `ALIYUN::DRDS::DrdsDB` | 目标实例已存在，传入 `DrdsInstanceId`；资源不创建实例 |
| 已建库后想改拆分方式、挂载实例、存储类型、库名、编码、账号或密码 | 不能靠原地更新建库资源属性完成 | 官方属性表 10 个属性允许更新均为“否”，先按[数据库配置变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)判定替代路径 |
| 只读查询既有数据库属性 | `DATASOURCE::DRDS::DrdsDB` | 数据库已存在，传入 `DrdsDatabaseName`；资源没有实例 ID 属性 |
| 既有库由控制台/其他栈管理，栈更新后下游仍要最新库属性 | 数据源显式 `RefreshOptions=Always` | 默认 `Never` 栈更新时不重新查询；判定与输出复核见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md) |
| 本栈创建后确需读取库属性 | 先创建，再按同一库名查询并建立依赖 | 创建资源没有 `Fn::GetAtt` 返回属性，见[数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md) |

## 查阅路由（命中即读，满足停止条件即停）

先抽取调用方逐项写明的资源类型、逻辑 ID、生命周期、字段、输出表达式、条件与参数元数据，这些就是执行依据：逐项照写，不改用另一类资源，也不改写成另一种有效表达式；“必填/无默认值”以无 `Default` 表达，`Required` 等元数据键仅逐字点名才写。先读完本页再决定，不与本页读取并行发起根目录或在线检索；每次只读一页，按下表命中即停，不为确认通用写法多读专题或访问在线资料。调用方自定的参数名/逻辑 ID 不是产品字段，不据此做全库检索；已收录字段与枚举已离线核实，无需在线检索兜底。本地结论够用立即写模板并回读；调用方已逐项写明绑定与取值时最多读[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)一页，不并行打开其他专题。

| 待决问题 | 专题 | 停止条件 |
| --- | --- | --- |
| 需求属于产品/实例形态（透明分布式、升级、规格、高可用） | [产品形态前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md) | 已明确是数据库对象操作时不读；该层未决前不填 DrdsDB 参数 |
| 建库配置能否原地更新（拆分、挂载、存储、库名、编码、账号、密码） | [数据库配置变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md) | 仅出现变更诉求时读；命中“否”先定替代路径，不直接提交属性更新 |
| 字段名、类型、枚举、列表长度或返回属性不明 | [能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) | 调用方字段已可一一绑定且输出方式已明确时不读；清单一致即绑定，不再在线核对 |
| 水平/垂直拆分未定或专属字段互斥冲突 | [拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md) | 调用方已逐项指定属性取值时直接绑定；多个拆分字段共存本身不是读取理由 |
| 栈更新后是否重新查询、默认与显式刷新取舍、更新后输出仍旧值 | [只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md) | 仅需 `RefreshOptions` 枚举、类型或绑定时读能力页即停；调用方已写明取值与绑定时不读 |
| 绑定、命名、无默认值、`NoEcho`、`AllowedValues` 不明或输入/类型/输出错误 | [数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md) | 调用方已逐项写明时按约定执行并回读，不为通用模板写法读 ROS 专题 |
| 本地结论缺失/冲突、在线访问失败、是否换工具重试 | [知识查阅顺序与离线重试决策](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md) | 本地够用时不读、不重试 |

业务标识符映射到 DrdsDB 且要求只读、不接管生命周期时，它是资源逻辑 ID，不是 ROS 导入/接管功能；用 `DATASOURCE::DRDS::DrdsDB`，不改用创建资源，也不为“导入/接管”类词检索根目录，规则见[数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。

创建与查询的衔接：创建资源没有 `Fn::GetAtt` 返回属性，输出引用资源自身时直接 `Ref` 逻辑 ID；仅当调用方要求输出库属性或下游确需属性时，才按同一库名先创建、再追加 `DATASOURCE::DRDS::DrdsDB` 并建立依赖，无属性需求不追加查询。

## 关键边界

- `DrdsInstanceId` 是 PolarDB-X/DRDS 实例 ID，`DrdsDatabaseName` 是数据库名，底层 RDS 实例 ID 是 `RdsInstance`/`InstDbName` 的输入对象；三类标识不能互相替代。
- `ALIYUN::DRDS::DrdsDB` 必填输入仅 `DrdsInstanceId`（String），目标实例必须已存在；其余字段、枚举、数量上限与返回值边界见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- `DATASOURCE::DRDS::DrdsDB` 按库名只读查询；输入、枚举与返回属性清单见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。输出库属性时用 `Fn::GetAtt` 读取返回属性，不用输入参数替代，也不要按 API/SDK 参数推断并添加实例 ID 等字段。
- 既有库配置变更不能靠原地更新建库资源属性完成，先按[数据库配置变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)判定。
- 两个 DrdsDB 资源都不管理实例、账号、网络或底层存储的完整生命周期；相关前提由既有资源或调用方满足。
- 本入口仅支撑产品选型、模板设计与离线结构判断，不表示实例库存、账号权限、部署可行性或运行时健康已经验证。

资料入口：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/) · [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) · [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

通用 ROS 模板结构与参数语法缺口先按[知识查阅顺序与离线重试决策](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)判断是否确需外部资料，再按调用方指定资料或官方 ROS 文档核对。
