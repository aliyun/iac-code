# SAE 命名空间常见故障与配置排查

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)。

## 何时采用

`DATASOURCE::SAE::Namespace` 已查询到命名空间详情，需要判断「此刻是否在发布」「最近一次发布结果如何」「命名空间被多少应用占用」时；或准备把查询结果当作发布结论、需要先行复核时。查询定位、同栈先建后查的接线与完整输出列表见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。

## 发布单判读：运行中与最近结果是两件事

[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)把发布单信息拆成三个独立输出，各自回答不同问题：

- `LastChangeOrderRunning`：命名空间是否有发布单运行，只描述取值时刻的运行状态。
- `LastChangeOrderStatus`：最近一次发布单状态，是继续核对发布结果的字段。
- `LastChangeOrderId`：发布单 ID，用来确认上述状态属于哪一次发布。

按以下顺序判读，前一步不能替代后一步：

1. **先确认查询命中目标命名空间**：核对输出的 `NamespaceId`、`NameSpaceShortId`、`BelongRegion` 与预期一致。查询成功只说明数据源取到了值，不说明命名空间内的发布结果，也不代表应用已按预期发布。
2. **再看是否有发布单运行**：`LastChangeOrderRunning` 只回答「此刻有没有发布单在跑」。显示没有运行中的发布单，可能是发布已结束，也可能从未发布过；已结束既可能成功也可能失败，不能据此判定最近一次发布成功。
3. **然后取最近结果**：同时读 `LastChangeOrderStatus` 与 `LastChangeOrderId`，把状态绑定到具体发布单。只取状态不取 ID，无法确认它对应哪一次变更，容易把历史发布的结果当成本次结果。若 ID 指向的不是要核对的那次变更，说明读到的是另一次发布：先复核查询命中的命名空间与地域，再重新查询或按该 ID 到发布单详情定位目标变更，不要把两次发布的结果混用。
4. **最近结果缺失或不足时标注未确认**：查询成功但取不到可用的 `LastChangeOrderId` 或最近状态时，没有可绑定核对的发布单，结论写「未确认」；缺失不能读成发布成功，也不能据此断定失败或从未发布，缺失原因回到官方定义与发布单入口核实。`LastChangeOrderStatus` 有取值也不等于发布已结束或成功，它只描述该发布单在查询时点的状态。
5. **运行中不下最终结论**：仍有发布单运行时变更尚未结束，需要最终结论就等运行结束后重新查询再判读。数据源输出是查询时点的快照，不会自行变化：`RefreshOptions` 为默认 `Never` 时更新栈也不重新查询，反复读同一输出仍是上次取值；要拿最新状态，需重新执行一次查询，或按[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)把 `RefreshOptions` 设为 `Always` 后更新栈。
6. **成功与否回到发布单本身核对**：需要断言某次发布成功或失败时，用 `LastChangeOrderId` 到 SAE 控制台的变更记录/变更详情继续核对（[查看变更记录](https://help.aliyun.com/zh/sae/view-change-records-2-0)），或通过 [DescribeChangeOrder](https://help.aliyun.com/zh/sae/api-sae-2019-05-06-describechangeorder) API 按发布单 ID 查询发布单信息，并确认该发布单确为要核对的那一次变更。该 API 的返回字段与数据源输出是两套定义，状态取值以对应官方页面为准，不混用。`LastChangeOrderStatus` 的取值集合与各值含义不在本页列举，按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查官方资源定义，或查 SAE 官方文档的发布单说明；不臆造枚举，也不把某个取值当作成功白名单，含义未确认前只如实转述状态与发布单 ID，不改写成成功或失败。

三个字段要在同一次查询结果里整组读取：运行状态、最近状态与发布单 ID 属于同一时点的快照，跨两次查询拼接会把不同时刻的信息当成同一个结论；需要最新取值时先让数据源重新查询，再整组重读。排查结论同样分三段陈述——查询是否命中目标命名空间、此刻是否有发布单运行、最近发布单是哪一次（`LastChangeOrderId`）及其状态（`LastChangeOrderStatus`）；缺哪段就标注未确认并回到对应核对入口，不把三段合并成「发布成功」。

**占用与运行中是两个维度**：同一份[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)里，`AppCount` 是命名空间内的应用个数，回答「有多少应用在用这个命名空间」；`LastChangeOrderRunning` 只回答「此刻有没有发布单在跑」。两者含义不同，不能互相替代或反推：没有运行中发布单，不说明命名空间空闲、没有应用承载或可以安全删除替换；应用个数也不说明发布是否正在进行、是否已完成。删除、替换命名空间或改绑网络前的占用与影响检查，见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)；检查结果的刷新与重查时点见[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。

## 易错边界

- 把「查询成功」「建栈或更新栈成功」当作「最近发布单成功」：前者只说明查询链路与栈操作完成。
- 把「无运行中发布单」读成发布成功，或把「有发布单运行」读成发布失败：`LastChangeOrderRunning` 只表达运行状态，取反也不能当作「发布成功」的布尔标志写进栈输出或告警断言。
- 只引用 `LastChangeOrderStatus` 而不带 `LastChangeOrderId`，结果无法定位到具体发布单。
- 把「查询成功」与「没有运行中发布单」组合起来推出「最近一次发布成功」，并写进栈输出、告警或验收结论：两个状态相加仍不构成发布结果，最近结果只能由最近发布单状态与发布单 ID 支撑。
- 把「最近一次发布单」直接等同于「当前运行中的发布单」或「上一次已结束的发布单」：官方定义只写明 `LastChangeOrderStatus` 是最近一次发布单状态，未界定它与运行中发布单的对应关系；用 `LastChangeOrderId` 确认是哪一次变更，对应关系未核实前按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查官方定义，不据此下成功或失败结论。
- 用 `NotificationExpired`（发布单通知是否过期）或 `AppCount`（应用个数）推断发布结果，它们不表达发布单状态。
- 在 `ALIYUN::SAE::Namespace` 上 `Fn::GetAtt` 发布单字段：创建资源只输出 `NamespaceId`，发布单详情只能取自数据源，逐项核对见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 栈更新后仍读到旧的发布单状态：先确认刷新策略是否让数据源重新查询，再判读结果。
- 状态取值未核实、官方摘录截断或页面抓取失败时，按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)继续核对，不补齐取值。

## 其他命名空间故障的去处

- 查询没有命中、定位条件与刷新策略、同栈先创建后查询的接线：[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- 参数绑定与命名、属性拼写、输出引用越界、资源与输出条件不一致：[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- 新建命名空间的必填属性与不可更新标识：[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- 存量命名空间纳管、导入支持与删除保护：[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。
- 迁入或替换前查询结果的刷新与重查时点：[SAE 命名空间查询刷新与迁移前运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。
- 隔离层级与 VPC 组合选错：[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)。
