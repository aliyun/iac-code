# 创建与查询指标命名空间

[返回云监控产品入口](knowledge://clouds/aliyun/products/cms/cms.md)。指标命名空间（指标仓库）用于存储自定义监控数据：创建用 `ALIYUN::CMS::Namespace`，查询已有仓库用 `DATASOURCE::CMS::Namespace`。

## 何时创建、何时复用

- 业务需要新的自定义指标存储空间、云上尚无可用仓库：创建 `ALIYUN::CMS::Namespace`，先规划名称与数据存储时长规格。
- 命名空间已在栈外存在（其他栈或手工创建），只需读取其信息：只声明 `DATASOURCE::CMS::Namespace` 查询，名称由调用方提供且须实际存在；不要为查询而重复创建资源。
- 同栈先创建后查询：数据源必须依赖创建资源，见下文「同栈依赖」。

## 创建：ALIYUN::CMS::Namespace

（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-namespace)）

- `Namespace`（string，必填）：命名空间名称，`AllowedPattern: ^[-a-z0-9]+$`，仅允许小写字母、数字和连字符（-）。无论直接写值还是经参数默认值提供，都须满足该模式。官方标注不允许更新，改名需评估资源替换影响。
- `Specification`（string，可选，可更新）：数据存储时长规格，默认 `cms.s1.3xlarge`。官方完整取值与时长为：`cms.s1.large` 15 天、`cms.s1.xlarge` 32 天、`cms.s1.2xlarge` 63 天、`cms.s1.3xlarge` 93 天、`cms.s1.6xlarge` 185 天、`cms.s1.12xlarge` 367 天。按数据保留需求选择，不要按规格名推断时长。
- `Description`（string，可选，可更新）：命名空间描述。
- `Fn::GetAtt` 可用输出属性：`CreateTime`、`Description`、`ModifyTime`、`Namespace`、`Specification`。官方文档未给出该资源 `Ref` 的返回值语义，不得断言；需要命名空间名称时用 `Fn::GetAtt` 取 `Namespace`。

## 查询：DATASOURCE::CMS::Namespace

（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cms-namespace)）

- `Namespace`（string，必填）：待查询的指标仓库名称，目标必须实际存在。资源 schema 未对查询名称列出 `AllowedPattern`，不得把创建资源的命名模式类推到查询取值。
- `RefreshOptions`（string，可选）：资源栈更新时数据源的刷新策略，`AllowedValues: Always, Never`。已核实 `Never` 表示栈更新时不刷新数据源；`Always` 的完整语义与默认值在提供的摘录中不完整，使用前以官方文档或 `GetResourceType` 确认，不在本文推断。
- `Fn::GetAtt` 可用输出属性与创建资源相同：`CreateTime`、`Description`、`ModifyTime`、`Namespace`、`Specification`；引用目标仍须是已声明的数据源本身。`Ref` 返回值语义同样未核实。

## 同栈依赖：先创建后查询

数据源 `Namespace` 通过内在引用指向创建资源时，ROS 据此建立隐式依赖（先创建、后查询）：

```json
"<查询资源ID>": {
  "Type": "DATASOURCE::CMS::Namespace",
  "Properties": { "Namespace": { "Fn::GetAtt": ["<命名空间资源ID>", "Namespace"] } }
}
```

- 数据源用字面量名称或参数传入、与创建资源无内在引用时，必须用 `DependsOn` 显式声明对创建资源的依赖，否则查询可能先于创建执行而查不到命名空间。
- 命名空间已存在于栈外时，`Namespace` 由调用方提供实际名称（如 `{"Ref": "<已声明String参数>"}`），无需创建资源，也不建立对创建资源的依赖，但须自行保证该名称真实存在。

## 易错边界

- 数据源不会创建缺失的命名空间；「查询已有」与「新建仓库」是两种不同的资源选择，不可混用。
- 按环境条件决定是否创建/查询、输出如何挂条件，见[按环境条件选择资源与输出](knowledge://clouds/aliyun/products/cms/conditional-deployment.md)。
