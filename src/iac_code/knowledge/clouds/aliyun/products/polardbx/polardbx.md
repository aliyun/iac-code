# 云原生分布式数据库 PolarDB-X（DRDS）产品入口

云原生数据库 PolarDB 分布式版（简称 PolarDB-X）是阿里云面向高吞吐、大存储、低延时、易扩展和超高可用需求研发的云原生分布式数据库（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。本入口覆盖 PolarDB-X 1.0（DRDS）的数据库对象资源：`ALIYUN::DRDS::DrdsDB` 在已有实例上创建数据库，`DATASOURCE::DRDS::DrdsDB` 按库名只读查询既有数据库。DRDS 只是 PolarDB-X 1.0 在 ROS 类型名中的历史标识；本产品专题全部位于 `products/polardbx/`，完整路径已在下文列出，无需按类型名检索或列目录确认。

## 核心选型（结论）

| 需求 | 结论 | 关键前提 |
| --- | --- | --- |
| 仅评估、选择或升级产品/实例形态 | 暂不声明 DrdsDB 资源 | 先在产品/实例层决策，仅此时读[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)；对象层请求已明确时跳过本行 |
| 在已有实例上创建数据库 | `ALIYUN::DRDS::DrdsDB` | 目标实例已存在并传入 `DrdsInstanceId`；资源不创建实例、账号、网络或底层存储；条件字段见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) |
| 只读查询既有数据库属性 | `DATASOURCE::DRDS::DrdsDB` | 库已存在并传入 `DrdsDatabaseName`；没有实例 ID 属性，不接管生命周期；输入与返回属性见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) |
| 改既有库拆分、挂载实例、存储类型、库名、编码、账号或密码 | 不能靠原地更新建库资源属性完成 | 官方属性表 10 个属性允许更新均为“否”，见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md) |
| 既有库由控制台/其他栈管理，栈更新后下游仍要最新库属性 | 数据源显式 `RefreshOptions=Always` | 默认 `Never` 栈更新时不重新查询；仅出现栈更新后重查行为诉求时见[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md) |
| 本栈创建后确需读取库属性 | 先创建，再按同一库名查询并建立依赖 | 创建资源没有 `Fn::GetAtt` 返回属性；字段与依赖核对见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) |

## 查阅路径：对象层请求已明确（资源选择已定）→ 直达两步，命中即停

触发前提：调用方已写明在既有实例上建库或按库名只读查询，或已给出资源类型、逻辑 ID 与字段绑定（含创建后查询顺序）。此时产品形态、拆分、刷新、操作、变更专题都不是前置，不预读。

1. 只读[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)一页，按其“绑定前核对清单”核对必填与创建时条件字段、依赖和返回属性。
2. 一致即写入调用方指定的模板路径，再用该真实文件路径一次完成回读与结构校验，**到此停止**。

下列都不是缺口，不做：

- **不检索**：不 grep/glob/列目录，含根目录按类型名查存在性、写模板前列工作区。入口已列全专题路径；知识库只收录字段与决策，不含完整模板样例，grep 找样例没有新增信息。
- **不在线“再确认”**：必填、枚举与返回属性以上述页为准，官方链接只作溯源。抓取失败（如域名解析失败）时本地结论已够就直接继续，不重试、不换工具，也不转为本地 grep。
- **不转读操作/刷新专题**：调用方已写出的命名规则（如按逻辑 ID 拼接属性原名）、参数键、取值限制（含枚举覆盖与排序）或 `RefreshOptions` 绑定直接执行；仅点名属性未给取值＝按调用方命名与无默认值约定参数化。

## 查阅路径：其余情形（按决策先后，仅未定项才读）

1. 形态或资源选择未定：涉及实例形态、版本、规格、升级，或没写明建库还是只读查询 → [产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)，这是该页唯一触发前提。
2. 出现既有库变更诉求 → [变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)，命中“否”先定替代路径再提交；无变更诉求不读。
3. 拆分方式未定或专属字段互斥冲突 → [拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
4. 刷新策略未定、默认与显式取舍、更新后输出仍旧值 → [刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)；仅需枚举/类型/绑定/排序或已写明取值时不读。
5. 绑定归属、命名规则或参数键未写明，或输入/类型/输出报错 → [创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。
6. 本地结论缺失或冲突、在线访问失败、是否换工具重试 → [知识查阅顺序与离线重试决策](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)；本地够用时不读、不重试。

能一页定案就不开第二页，仅未定项才并行核对两个已命中专题，读完再决定。调用方逐项写明的资源类型、逻辑 ID、生命周期、字段、输出表达式、条件与参数元数据是执行依据，逐项照写，不改用另一类资源或另一种有效表达式；调用方自定参数名与逻辑 ID 不是产品字段，不据此检索全库；通用骨架、命名或元数据建议不新增未点名键。

## 关键边界

- `DrdsInstanceId`、`DrdsDatabaseName` 与底层 RDS 实例 ID 指向不同对象，不能互相替代；`DrdsDatabaseName`、`RefreshOptions` 只是数据源输入，创建资源没有这两个属性。字段、枚举、数量上限与返回属性见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- 输出库属性用 `Fn::GetAtt` 读数据源返回属性，不用输入参数替代；调用方指定输出引用资源自身时用 `Ref` 逻辑 ID。仅当调用方要求输出库属性或下游确需属性时才追加查询，无属性需求不追加。
- 透明分布式、默认主键拆分、标准版原地升级企业版、集中式/分布式一体化、HTAP 和高可用属于产品/实例层能力，不是建库参数，也不是追加查询的理由。
- 调用方把业务名称映射到 DrdsDB 且要求只读、不接管生命周期时，该名称是资源逻辑 ID，不是 ROS 导入/接管功能；用数据源，不改用创建资源，也不为“导入/接管”类词检索根目录。
- 两个 DrdsDB 资源都不管理实例、账号、网络或底层存储的完整生命周期；相关前提由既有资源或调用方满足。本入口支撑产品选型、模板设计与离线结构判断，不表示实例库存、账号权限、部署可行性或运行时健康已验证。

资料入口：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/) · [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) · [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。通用 ROS 模板结构与参数语法缺口先按[知识查阅顺序与离线重试决策](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)判断是否确需外部资料，再按调用方指定资料或官方 ROS 文档核对。
