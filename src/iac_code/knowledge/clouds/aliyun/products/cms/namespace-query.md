# 查询与复用已有指标仓库

## 何时采用

仓库已存在（云上已有，或同一模板内创建），需要读取其名称、描述、存储规格或创建/修改时间时，用 `DATASOURCE::CMS::Namespace` 按名称查询。它是只读数据源，不创建、不修改、不管理仓库生命周期；查询目标必须实际存在，否则查询失败。需要新建仓库时见[创建指标仓库并选择存储时长](knowledge://clouds/aliyun/products/cms/namespace-create.md)。

官方资源定义：https://help.aliyun.com/zh/ros/developer-reference/datasource-cms-namespace

## 场景一：复用栈外已有仓库

- 只声明数据源。`Namespace`（string，必填）填待查询的指标仓库名称，通常由调用方提供，如 `{"Ref": "<已声明的String参数>"}`。
- 不声明创建资源，也不建立对创建资源的依赖；名称是否真实存在由调用方保证。
- 官方定义未对数据源 `Namespace` 列出 `AllowedPattern`，不得把创建资源的 `^[-a-z0-9]+$` 类推为查询名称的校验规则。

## 场景二：同栈先创建后查询

- 推荐内在引用：数据源 `Namespace` 写 `{"Fn::GetAtt": ["<创建资源逻辑ID>", "Namespace"]}`，ROS 据此建立隐式依赖——先创建仓库，再执行查询。
- 名称用字面量或参数、与创建资源没有内在引用时，必须在数据源上用 `DependsOn` 显式声明对创建资源的依赖，否则查询可能先于创建执行而查不到仓库。
- 创建侧的命名格式与存储规格约束见[创建指标仓库并选择存储时长](knowledge://clouds/aliyun/products/cms/namespace-create.md)。

最短局部片段（字面量名称 + 显式依赖，`CmsNamespace` 为同栈创建资源的逻辑 ID）：

```json
"Type": "DATASOURCE::CMS::Namespace",
"DependsOn": "CmsNamespace",
"Properties": { "Namespace": "my-metrics" }
```

## 刷新策略

`RefreshOptions`（string，可选）：堆栈更新时数据源的刷新策略，仅数据源拥有该属性，不要配置到创建资源。官方 schema 的 `AllowedValues` 为 `Always`、`Never`。已核实 `Never` 表示堆栈更新时不刷新数据源；`Always` 的完整语义与省略时的默认值在官方摘录中未完整给出，对刷新行为有明确要求时先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cms-namespace)确认各取值语义，再显式写入。

## 输出与引用

- `Fn::GetAtt` 可用输出属性：`CreateTime`、`Description`、`ModifyTime`、`Namespace`、`Specification`，与创建资源的输出列表恰好相同，但引用目标必须是已声明的对应资源，属性名不能跨资源混用。
- 列表相同不代表信息来源相同：数据源的输出来自被查询的已有仓库，创建资源的输出来自本栈创建的仓库；按信息实际来源选择引用目标，可导出名称、存储规格、创建/修改时间等信息。
- `Ref` 返回值语义未核实（判断见主入口的关键约束）；需要名称时优先用已核实的 `Fn::GetAtt` `Namespace`。

## 易错边界

- 同栈组合中漏掉内在引用或 `DependsOn` 是最常见的时序错误：静态校验难以发现，部署时表现为查询不到刚创建的仓库。
- 数据源不会“顺带创建”仓库；发现名称缺失时先确认业务上是复用还是新建，再决定资源组合，而不是给数据源补创建属性。
- 对查询名称套用创建侧命名模式做静态校验：官方定义未给出该约束，不应据此判失败。
