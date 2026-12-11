# 创建指标仓库并选择存储时长

## 何时采用

业务需要一个新的自定义监控数据容器时，用创建型资源 `ALIYUN::CMS::Namespace` 创建指标命名空间（指标仓库），由它负责仓库生命周期。只创建不查询时，仅声明本资源即可，需要导出名称等信息时通过输出属性获取。仓库已在云上存在、只需读取其规格或时间信息时不要重复创建，改用[查询与复用已有指标仓库](knowledge://clouds/aliyun/products/cms/namespace-query.md)。

官方资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-namespace

## 命名约束

- `Namespace`（string，必填）：仓库名称，官方定义给出 `AllowedPattern: ^[-a-z0-9]+$`，仅允许小写字母、数字和连字符（-）；大写字母、下划线、中文等都不合法，不要因连字符合法而放宽其他字符。
- 校验对象是最终传入该属性的字面量取值，包括参数默认值；名称由调用方参数提供且无默认值时，静态阶段无法核对取值，只能提示调用方遵守该模式。
- 该模式仅属于创建资源，数据源侧的同名属性未列出模式，不要把它当成查询名称的校验规则。

## 存储时长规格怎么选

- `Specification`（string，可选）：数据存储时长规格。官方 schema 的 `AllowedValues` 为 `cms.s1.large`、`cms.s1.xlarge`、`cms.s1.2xlarge`、`cms.s1.3xlarge`、`cms.s1.6xlarge`、`cms.s1.12xlarge`，启用时取值必须是其中之一。
- 已核实 `cms.s1.large` 对应 15 天数据存储；其余规格的具体时长与省略该属性时的默认值在官方摘录中被截断，使用前查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-namespace)或 `GetResourceType` 确认，不要按规格名倍数推断天数。仅在确有存储时长要求时写入。
- `Description`（string，可选）：仓库描述，无额外约束。可选属性的取舍与“明确指定即使等于默认值也显式写入”的判断见主入口。

最短局部片段（仅示意 `Properties` 写法，引用参数需已声明）：

```json
"Properties": {
  "Namespace": { "Ref": "NamespaceName" },
  "Specification": "cms.s1.large"
}
```

## 输出与引用

- 属性均为 `Properties` 下的平铺字符串字段（完整路径 `Resources.<逻辑ID>.Properties.<属性名>`），无嵌套配置对象；不得凭字段名或 API/SDK 参数推断属性层级，其他字段以官方资源定义为准。
- `Fn::GetAtt` 可用输出属性：`CreateTime`、`Description`、`ModifyTime`、`Namespace`、`Specification`，可导出为模板输出，或供同栈数据源与其他资源引用。需要仓库名称时用 `Namespace` 属性，例如 `{"Fn::GetAtt": ["<仓库资源逻辑ID>", "Namespace"]}`（尖括号为占位符）。
- `Ref` 返回值语义未核实，不要假设 `Ref` 等价于名称，判断见主入口的关键约束。

## 易错边界

- 把 `Specification` 的枚举当作存储天数白名单：枚举核实的是规格名，天数只有 `cms.s1.large` 已核实。
- 名称模式只适用于本创建资源，对数据源查询名称套用该模式做静态校验会误判。
- 存储规格是创建资源的输入属性，数据源侧只能作为输出读取，不能给数据源配置存储规格。
