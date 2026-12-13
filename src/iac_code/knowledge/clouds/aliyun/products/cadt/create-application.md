# 创建 CADT 应用与查询模板

返回主入口：[云速搭 CADT（BPStudio）](knowledge://clouds/aliyun/products/cadt/cadt.md)。

## 何时采用

- 把已有 CADT 模板创建为新应用：声明 `ALIYUN::BPStudio::Application`，它依据模板创建应用，依赖一个已存在的 CADT 模板标识。
- 创建前需要模板的名称、拓扑/图片 OSS 地址等元数据，或希望应用依赖查询结果而非硬编码：先用 `DATASOURCE::BPStudio::Template` 按 `TemplateId` 只读查询，不创建云资源。
- 需要读取的是已有应用（而非模板）的状态、名称、资源组等详情：改用[按应用 ID 查询应用详情](knowledge://clouds/aliyun/products/cadt/query-application-details.md)，本页两个资源都不提供该能力。

## 依赖与关键属性

`ALIYUN::BPStudio::Application`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bpstudio-application)）：

- 必填 `TemplateId`：指向已存在的 CADT 模板，是应用对模板标识的依赖；必填 `TopoUrl`、`ImageUrl`：分别为 OSS 中拓扑文件（Topo.json）与架构图片的地址。缺任一项不满足 schema 约束。
- 可选 `ApplicationName`（自定义应用名）、`ResourceGroupId`（归入指定资源组）：仅在用户要求时写入，不主动补默认值。
- `Fn::GetAtt` 可用输出：`ApplicationId`、`ApplicationName`、`ImageUrl`、`ResourceGroupId`、`TemplateId`。没有 `TopoUrl` 输出；要回读拓扑地址，从模板数据源的 `TopoUrl` 输出获取。
- 上述属性均为 String 标量，直接位于 `Properties` 下，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。

两种取值方式均有效，按用户要求选择，不要把某种场景选择推广为产品全局限制：

1. 调用方直接提供：应用的三个必填属性分别 `Ref` 已声明的 String 参数，无需引入数据源。
2. 先查询后创建：数据源查询模板，应用通过 `Fn::GetAtt` 引用数据源输出，建立对模板标识及其 OSS 文件的依赖。

调用方已显式指定某个属性的参数名时，该属性直接 `Ref` 那个已声明参数，不再为同一属性另建默认命名参数；输入绑定与输出引用的逐项核对口径见[按应用 ID 查询应用详情](knowledge://clouds/aliyun/products/cadt/query-application-details.md)。

`DATASOURCE::BPStudio::Template`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-template)）：

- 必填查询条件 `TemplateId`。输入 `Properties.TemplateId` 是查询条件，输出 `TemplateId` 是查询结果，可作应用的模板标识来源，二者同名不同义。
- `Fn::GetAtt` 可用输出：`CreateTime`、`Description`、`ImageUrl`、`ResourceGroupId`、`TemplateId`、`TemplateName`、`TopoUrl`。
- 可选 `RefreshOptions`：schema 摘要给出 AllowedValues `Always`、`Never`，`Never` 表示更新栈时不刷新数据源；其默认值与 `Always` 的完整语义未在离线官方材料中给出，依赖默认行为前先查官方 schema 或上方文档确认，不得臆断，也不能把应用详情数据源的默认 `Never` 结论照搬到这里。仅在需要显式控制刷新行为时设置。

## 局部示例：先查询模板再创建应用

以下仅为 `Resources` 内的资源片段与 `Outputs` 内的输出片段，不是完整模板。`TemplateIdParam` 为调用方另行声明的 String 参数，不预设默认值；`TemplateQuery`、`App`、`AppId`、`AppTemplateId` 均为占位符，交付时以用户指定名称逐字替换。示例仅含必填属性。

`Resources` 片段：

```json
"TemplateQuery": {
  "Type": "DATASOURCE::BPStudio::Template",
  "Properties": {
    "TemplateId": { "Ref": "TemplateIdParam" }
  }
},
"App": {
  "Type": "ALIYUN::BPStudio::Application",
  "Properties": {
    "TemplateId": { "Fn::GetAtt": ["TemplateQuery", "TemplateId"] },
    "ImageUrl": { "Fn::GetAtt": ["TemplateQuery", "ImageUrl"] },
    "TopoUrl": { "Fn::GetAtt": ["TemplateQuery", "TopoUrl"] }
  }
}
```

`Outputs` 片段：

```json
"AppId": { "Value": { "Fn::GetAtt": ["App", "ApplicationId"] } },
"AppTemplateId": { "Value": { "Fn::GetAtt": ["App", "TemplateId"] } }
```

- 应用对模板标识的依赖体现为 `{"Fn::GetAtt": ["TemplateQuery", "TemplateId"]}`；`ImageUrl`、`TopoUrl` 取自数据源同名输出，即该模板在 OSS 中的图片与拓扑地址，无需硬编码。
- 可验证输出：应用 ID 用 `{"Fn::GetAtt": ["App", "ApplicationId"]}`；模板 ID 用 `{"Fn::GetAtt": ["App", "TemplateId"]}` 或数据源的 `TemplateId` 输出。被取属性必须出现在对应资源的输出列表中。
- 若用户要求属性直接 `Ref` 参数，按用户表达式逐项写入，不套用本示例的数据源写法。
- 片段只表达资源依赖与输出引用，可通过离线结构校验；云端校验需另行通过 ROS `ValidateTemplate` 执行，离线校验不代表部署、库存或权限已验证。

## 易错边界

- 两个类型的 `Fn::GetAtt` 输出列表不可互换：应用没有 `TopoUrl`、`TemplateName`、`CreateTime`、`Description` 输出；模板数据源没有 `ApplicationId`、`ApplicationName`、`Status` 输出。
- 必填属性缺失不满足 schema 约束：应用缺 `ImageUrl`、`TemplateId`、`TopoUrl` 任一项，或模板数据源缺 `TemplateId`，均不合规。
- `ImageUrl`/`TopoUrl` 是 OSS 地址字符串；本页不验证 OSS 对象存在性与访问权限，不得虚构地址取值。
- `RefreshOptions` 写成 `Always`/`Never` 之外的值不合规；给可选属性主动补默认值、用示例占位符名替代用户指定的逻辑 ID 都是常见错误。
