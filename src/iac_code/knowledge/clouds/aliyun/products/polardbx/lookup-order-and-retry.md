# PolarDB-X 知识查阅顺序与离线重试决策

本页处理本产品知识库的查阅顺序、检索工具选择和访问失败后的处理，用于避免重复读取、跨产品检索和无效在线重试。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。产品/实例形态与数据库对象操作的分界见 [PolarDB-X 产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)；字段与返回值边界见 [PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。依据：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)、[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

## 何时采用

- 调用方已逐项写明资源类型、字段、输出和参数元数据时，本页不需要读取；入口的直达判定已可停止。
- 已读完调用方需求和产品入口，但不确定下一步应读哪个专题、是否需要在线资料，或在线工具返回访问失败。
- 需要判断“本地知识是否足够”“是否换工具重试”“是否扩大检索范围”。
- 不适用于产品能力、字段含义或字段组合本身；这些结论分别在对应专题中查找。

## 查阅顺序与停止条件

每次只读一页；入口已定位产品时不做 `knowledge://` 根目录检索，也不并行打开多个专题。调用方写明“另传属性”但未给取值时，按[数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)的“可选属性点名即输入”处理，不为默认值检索。

1. **先判层**：需求涉及透明分布式、默认主键拆分、标准版原地升级企业版、实例版本/规格或高可用等产品/实例形态时，先读[产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)，在该层完成决策前不填 DrdsDB 参数；已是数据库对象操作时继续。
2. **再读调用方约束**：抽取 ROS 类型、资源逻辑 ID、生命周期要求、字段、输出表达式和参数约束。调用方逐项写明的要求优先执行；不要为了确认通用写法而读取专题。
3. **只在出现变更诉求时读变更可行性专题**：调用方只是新建或传递已写字段时，不读[PolarDB-X DrdsDB 数据库配置变更可行性与提交前排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)；出现修改既有库拆分、挂载实例、存储、库名、编码、账号或密码的诉求时读取，完成可更新性与替代路径判定后停止。
4. **再用产品入口选资源**：入口表格已给出 `ALIYUN::DRDS::DrdsDB` 与 `DATASOURCE::DRDS::DrdsDB` 的用途和前提。资源选择已由调用方或入口明确时停止。
5. **只在字段或输出缺失时读能力页**：调用方列出的属性能一一绑定且入口已给出输出方式时，不读[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；需要类型、枚举、列表长度或返回属性时读取，绑定完成后停止。
6. **只在拆分未定或互斥冲突时读拆分页**：调用方仅要求传递指定字段且未要求选择水平/垂直时，不读[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；多个拆分专属字段共存本身不是读取理由，除非出现互斥冲突或调用方要求判断。
7. **只在复用/查询/依赖或参数约束未明时读操作页**：调用方已写明命名、类型、`NoEcho`、`AllowedValues`、输出引用和是否查询时，不读[数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)；出现输入、类型或输出错误时再读取对应排错段。
8. **写模板并回读**：得到资源选择和字段绑定后，直接写模板，再按调用方清单逐项回读。不要在写模板前重复读取已经覆盖结论的专题，也不要为确认通用骨架再读取 ROS 通用页面。

## 检索工具选择

- **产品目录固定**：PolarDB-X/DRDS 专题统一在 `products/polardbx/`。ROS 类型名中的 `DRDS` 只是历史标识，不据此检索 `products/drds/`；不知道结论所在页时，先读产品入口，再按本页顺序选择专题。
- **本地知识优先**：本产品字段、返回值和层级边界先从入口与专题获取。已知专题路径时直接读取该页；只有不知道结论所在页时，才在 `products/polardbx/` 内用准确 ROS 类型名检索。不要用 `knowledge://` 根目录、父目录、跨产品目录、运行日志、验证器内部实现或无关数据源页面推断 DrdsDB schema，也不要在已读页面仍足够时重复 grep 本目录。技能要求读通用 ROS 规范时，只用于模板结构或参数语法缺口，不用其发现本产品字段。
- **官方资料按缺口读取**：只有本地结论缺失、冲突，或需核对目标环境 schema 时，才读取官方资源定义；不要为了“再确认”重复访问入口已列出的链接。
- **目标环境 schema 用 `GetResourceType`**：涉及当前环境是否支持某字段、枚举或返回值时，以实时 `GetResourceType` 结果与官方资源文档为准。
- **不要用猜测补缺**：官方摘要未列出的字段、条件或返回值不能推断为不存在或不受支持；保留未核实点并说明查询入口。

## 访问失败后的处理

- 先判断本地结论是否足以完成当前任务：调用方清单、产品入口和当前专题已能确定资源、字段、类型和输出时，直接继续，不再换另一个在线工具重试。
- 本地结论已足够时，一次在线失败不触发后续检索、本地 grep 或通用页面读取；直接继续交付并保留失败事实。
- 本地结论不足且失败为网络不可达类错误时，先判断缺口是否仍必须在线核对。确需核对时，最多用同一工具对同一缺口重试一次；仍失败则记录未核实点并停止，不在同一问题下切换搜索、抓取、grep 或扩大范围。
- 需要继续核对时，只选择与缺口直接对应的官方资源定义或 `GetResourceType`，不读取其他产品示例、无关文档或全量历史轨迹。
- 保留失败与未核实结论，不用未访问的官方页面推断字段；也不把在线访问成功本身当作产品可行性验证。

## 容易踩什么坑

- **重复读取**：入口已给出资源选择，仍读取产品形态专题；调用方已列全部字段，仍读取拆分和操作专题。
- **重复在线访问**：本地结论足够时仍访问官方链接，或在一个在线工具失败后立即换另一个工具重试。
- **扩大检索范围**：从产品目录扩大到根目录、其他产品或无关数据源页面，用相似字段推断本产品 schema。
- **忽略调用方显式约束**：为确认通用参数写法而覆盖调用方逐项写明的绑定、命名或元数据。
- **把未核实当不存在**：官方摘录未给出默认值或完整枚举时，不推断；改为链接官方完整定义并保留待核对点。
