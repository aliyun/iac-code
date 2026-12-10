# 创建与复用指标仓库

返回产品入口：[云监控（CloudMonitor）](knowledge://clouds/aliyun/products/cms/cms.md)。

## 何时新建、何时复用

- 自定义监控数据需要一个新的指标仓库，且希望随栈创建、随栈销毁：声明 `ALIYUN::CMS::Namespace`（创建型）。
- 仓库已由其他栈或控制台创建，本栈只消费它的信息：只声明 `DATASOURCE::CMS::Namespace`（只读数据源），由调用方传入真实存在的名称（如 `{"Ref": "<已声明String参数>"}`）；不需要创建资源，也不建立对创建资源的依赖，但须自行保证名称实际存在，否则查询失败。
- 同栈先建后查：两类资源同时声明，数据源引用创建资源，见下文「资源依赖与执行顺序」。

## 创建指标仓库：ALIYUN::CMS::Namespace

官方资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-namespace

属性均为 `Properties` 下的平铺字符串字段，无嵌套配置对象。影响设计与校验的项：

- `Namespace`（String，必填）：仓库名称，schema 的 `AllowedPattern` 为 `^[-a-z0-9]+$`，仅允许小写字母、数字和连字符（-）；字面量取值与传入该属性的参数默认值都必须匹配。官方属性表标注不允许更新：改名不能靠栈内更新完成，需按更换资源评估。
- `Specification`（String，可选，允许更新）：数据存储时长规格，schema 的 `AllowedValues` 为 `cms.s1.large`、`cms.s1.xlarge`、`cms.s1.2xlarge`、`cms.s1.3xlarge`、`cms.s1.6xlarge`、`cms.s1.12xlarge`。官方属性表给出的对应时长依次为 15、32、63、93、185、367 天，并标注 `cms.s1.3xlarge`（93 天）为默认值；注意同页示例的参数描述将 `cms.s1.12xlarge` 写为 376 天，与属性表的 367 天不一致，依赖该精确天数前以官方资源定义或 `GetResourceType` 复核，不得按规格名推算。存储时长与档位倍数不成线性比例，按保留需求选档。仅在需要明确保留时长时写入该属性；业务有明确要求时即使与默认值一致也显式写入，避免依赖隐含默认。
- `Description`（String，可选，允许更新）：仓库描述，按需启用。

`Fn::GetAtt` 可用输出属性：`CreateTime`（创建时间戳，官方示例标注单位为毫秒）、`ModifyTime`（最后修改时间）、`Description`、`Namespace`、`Specification`。需要仓库名称且未指定引用写法时，使用已核实的 `{"Fn::GetAtt": ["<仓库资源ID>", "Namespace"]}`。

## 查询已有仓库：DATASOURCE::CMS::Namespace

官方资源定义：https://help.aliyun.com/zh/ros/developer-reference/datasource-cms-namespace

只读数据源，不创建、不修改、不管理命名空间；查询目标必须实际存在（云上已有，或同栈资源先行创建）。

- `Namespace`（String，必填，允许更新）：待查询的指标仓库名称。官方属性表对该属性的约束为「无」，未列出 `AllowedPattern`；不得把创建资源的命名模式检查套用到查询名称，否则会误判合法查询输入。
- `RefreshOptions`（String，可选，允许更新）：资源栈更新时数据源的刷新策略，schema 的 `AllowedValues` 为 `Always`、`Never`。已核实 `Never` 表示栈更新时不刷新数据源，沿用已有查询结果；`Always` 的完整语义与默认值在离线摘录和官方页面抽取中均未完整呈现，需要「栈更新后读到仓库最新信息」时，先经上述官方文档或 `GetResourceType` 核实再选用，不要推断。仅在需要控制栈更新时的刷新行为时写入。

`Fn::GetAtt` 可用输出属性与创建资源相同：`CreateTime`、`Description`、`ModifyTime`、`Namespace`、`Specification`。列表相同不改变引用规则：`Fn::GetAtt` 仍只能指向本栈已声明的对应资源逻辑 ID。两类资源的上述输出属性均可经 `Fn::GetAtt` 作为 Outputs 的 Value 导出（名称、规格、创建/修改时间等）。

## 资源依赖与执行顺序

- 同栈创建加查询：数据源的 `Namespace` 通过 `{"Fn::GetAtt": ["<仓库资源ID>", "Namespace"]}` 指向创建资源时，ROS 依据该内在引用建立隐式依赖，先创建后查询。
- 数据源使用字面量名称、与创建资源无内在引用时，必须用 `DependsOn` 显式声明对创建资源的依赖，否则查询可能先于创建执行而查不到仓库。
- 最短局部片段（占位符须替换为实际已声明的资源与用户指定的命名，非完整模板）：

```json
"<查询逻辑ID>": {
  "Type": "DATASOURCE::CMS::Namespace",
  "Properties": {
    "Namespace": { "Fn::GetAtt": ["<仓库资源ID>", "Namespace"] }
  }
}
```

## 按条件启用创建或查询

需要按环境或开关差异化部署时，在 `Conditions` 中定义条件（常用 `Fn::Equals` 比较参数的 `Ref` 与字面量），并为资源与输出挂 `Condition`；未要求时不主动添加。最短局部片段：

```json
"Conditions": {
  "<条件名>": { "Fn::Equals": [{ "Ref": "<已声明环境参数>" }, "<启用取值>"] }
},
"Resources": {
  "<查询逻辑ID>": {
    "Type": "DATASOURCE::CMS::Namespace",
    "Condition": "<条件名>",
    "Properties": { "Namespace": { "Ref": "<已声明String参数>" } }
  }
}
```

- 条件为假时对应资源不创建、对应输出不导出；输出引用了挂条件的资源时，为该输出挂同一条件，避免条件为假时输出引用未创建的资源。
- 条件不豁免必填属性：数据源的 `Namespace` 仍必须提供；条件只控制是否创建与导出。
- 需要为每个环境值各声明一个条件时，未被任何资源或输出引用的条件也须保留在 `Conditions` 中。
- 该判断同样适用于[配置报警联系人](knowledge://clouds/aliyun/products/cms/alert-contact.md)；通用条件与函数约定见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- 命名模式检查只适用于创建资源：名称含大写字母或下划线会在创建资源上校验失败（参数默认值同样须满足）；数据源查询名称无此模式，套用会误判合法输入。
- 字面量名称查询漏写 `DependsOn`，导致查询先于创建执行。
- 按规格名推断存储时长，或未复核 `cms.s1.12xlarge` 的 367/376 天差异就采用精确天数。
- 试图通过栈更新修改仓库名称：`Namespace` 不允许更新。
- 描述字段名与必填性和报警联系人资源不同，易混用，见[配置报警联系人](knowledge://clouds/aliyun/products/cms/alert-contact.md)。
