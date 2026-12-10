# 开通服务可观测性（CMS2）

[返回云监控产品入口](knowledge://clouds/aliyun/products/cms/cms.md)。`ALIYUN::CMS2::ServiceObservability` 创建云监控服务可观测性实例，属于创建型资源。

## 何时采用

- 需要按类型开通服务可观测性并指定工作空间：用本资源，`Type` 与 `Workspace` 均必填。
- `Type` 取值 `apm`、`rum`，对应不同可观测性类型，具体语义以官方文档为准，不凭缩写推断能力范围。
- 工作空间的管理资源未在本页核实；需要创建或管理工作空间时查询目标官方 schema，不凭字段名推断。

## 关键约束与易错边界

（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms2-serviceobservability)）

- 类型前缀是 `CMS2`，与 `ALIYUN::CMS::*` 属不同资源类型命名空间；必须逐字写 `ALIYUN::CMS2::ServiceObservability`，不得改写为 `ALIYUN::CMS::ServiceObservability`。
- `Type`（string，必填）：取值仅 `apm`/`rum`；字面量取值（含传入该属性的参数默认值）必须在这两个值之内，经无默认值参数传入时由调用方保证取值合法。
- `Workspace`（string，必填）：服务可观测性所属工作空间，取值由调用方提供。schema 未给出长度、字符模式或存在性约束，不要套用 `ALIYUN::CMS::Namespace` 的名称模式。
- `Type`、`Workspace` 官方均标注不允许更新；变更类型或工作空间需评估资源替换影响。
- 区分三个同名 `Type` 的层级：资源类型声明在 `Resources.<逻辑ID>.Type`，本资源的可观测类型属性在 `Resources.<逻辑ID>.Properties.Type`，参数类型（如 `String`）在 `Parameters.<参数名>.Type`，不得混淆。
- `Fn::GetAtt` 输出属性仅 `Workspace`；文档未给出 `Ref` 返回值语义，不得断言其返回内容，需要工作空间名称时用 `Fn::GetAtt` 取 `Workspace`。
- 两个属性经参数传入时均用 `String` 参数并以 `Ref` 引用。

最短局部片段（尖括号为占位符）：

```json
"<资源逻辑ID>": {
  "Type": "ALIYUN::CMS2::ServiceObservability",
  "Properties": {
    "Type": { "Ref": "<类型参数>" },
    "Workspace": { "Ref": "<工作空间参数>" }
  }
}
```

- 仅在特定环境开通并导出时，条件不豁免 `Type`、`Workspace` 的必填性与取值约束，写法见[按环境条件选择资源与输出](knowledge://clouds/aliyun/products/cms/conditional-deployment.md)。
