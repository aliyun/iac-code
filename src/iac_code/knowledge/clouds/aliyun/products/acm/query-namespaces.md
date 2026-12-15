# 查询 ACM 命名空间清单

创建侧判断见[创建与复用 ACM 命名空间](knowledge://clouds/aliyun/products/acm/manage-namespaces.md)。

## 查询能力与适用场景

`DATASOURCE::ACM::Namespaces` 是只读数据源，返回当前账号的命名空间清单，不创建、不修改、不删除命名空间（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-acm-namespaces#concept-086dee7)）。适合三类操作：

- 复用已有命名空间前，盘点当前有哪些命名空间及其 ID。
- 判断某个环境是否已有命名空间，避免重复创建。
- 核对各命名空间的配置数与配额余量，决定配置写入是否还有空间。

独立查询已有命名空间时不依赖任何创建资源，`Properties` 可以是空对象。官方语法块仅有 `RefreshOptions` 一个入参，没有按名称或 ID 过滤的查询参数，只能取全量清单：需要单个命名空间时，在结果侧按 `NamespaceName` 或 `NamespaceId` 筛选，或用创建资源的输出、由调用方传入；不要臆造过滤属性，也不要把全量清单当成精确查询结果。确需其他查询能力时先查 ROS `GetResourceType` 确认。

## 栈更新时是否重新查询

`Properties.RefreshOptions` 可选，String，允许更新，有效值只有 `Always` 与 `Never`，默认 `Never`（同上官方资源文档）：

- `Never`：资源栈更新时不刷新数据源，沿用已有查询结果；命名空间在栈外发生变化时，栈内看到的列表可能滞后。
- `Always`：每次资源栈更新都重新查询；下游输出或判断依赖最新列表（例如命名空间会在栈外新增）时选择它。

```json
"Properties": {"RefreshOptions": "Always"}
```

该属性只影响资源栈更新时的刷新行为，不是创建时的查询开关。默认值已能满足一次性盘点，没有刷新诉求时不主动补写这个可选属性。取值也可用 `Ref` 引用已声明的 String 参数传入，但实际取值必须落在 `Always` / `Never` 内。

## 返回结构与容量判断

`Fn::GetAtt` 可取两个顶层属性（同上官方资源文档）：

- `NamespaceIds`：命名空间 ID 列表，适合直接作为输出或后续引用的候选集合。
- `Namespaces`：命名空间详情列表，用于逐项核对。

```json
{"Fn::GetAtt": ["<数据源逻辑 ID>", "NamespaceIds"]}
```

`Namespaces` 的列表项字段为 `NamespaceId`、`NamespaceName`（String）与 `Type`、`Quota`、`ConfigCount`（Integer）：

- `Type=1` 是默认命名空间，`Type=2` 是自定义命名空间；区分「账号自带的默认空间」与「模板新建的空间」用它，不要靠名称猜测。
- `Quota` 是配置数上限，`ConfigCount` 是当前配置数，两者相减得到余量；接近上限时应规划新的命名空间或调整容量，而不是继续往里写配置。配额能否调整、如何调整属 ACM 产品能力，按 ACM 产品文档核实，不要在本资源上臆造配额属性。

列表项字段不是顶层输出属性：先用 `Fn::GetAtt` 取 `Namespaces`，再读取列表项，不能把 `NamespaceName`、`Quota` 等直接写在 `Fn::GetAtt` 的属性名位置。

## 易错边界与未核实项

- 与创建资源同栈时的 `DependsOn` 顺序、条件相容与一致性取舍，见[创建专题](knowledge://clouds/aliyun/products/acm/manage-namespaces.md)；不要以查询结果作为创建成功的判据。
- 数据源 `Ref` 的返回值语义未核实，输出用 `Fn::GetAtt`；输出属性的资源归属见入口「关键约束」。
- 查询返回内容取决于云端执行，离线校验只核对语法与引用，不证明清单内容、权限或即时一致性。
- 摘要未列出的其他入参与输出属性按未核实处理，按入口的查证顺序先取 schema 再使用。

## 官方来源

- `DATASOURCE::ACM::Namespaces` 资源定义、刷新策略与输出结构：https://help.aliyun.com/zh/ros/developer-reference/datasource-acm-namespaces#concept-086dee7
