# 别名创建与灰度发布（旧版 FC 2.0）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

`ALIYUN::FC::Alias` 用于为旧版 FC 2.0 服务创建别名，把一个固定名称指向已发布的服务版本：调用方按别名调用，后续切换版本只改别名指向，不改调用方引用（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-alias)）。典型场景：服务与版本已存在（名称/版本号由参数传入）或同栈声明（`ALIYUN::FC::Service`、`ALIYUN::FC::Version`），需要为版本提供稳定调用入口；灰度发布时在别名上再配灰度版本与权重，让部分流量进入新版本。

- 只需读取已有服务下的别名名称列表时，用只读数据源 `DATASOURCE::FC::Aliases`（见[服务别名查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md)），它不创建、不修改别名；需要新建别名或调整灰度分流时声明本管理资源，数据源做不到。
- 本类型属旧版 `ALIYUN::FC::*` 体系，别名挂在服务下；FC3 无 Service 层级，FC3 函数不套用本类型，函数级版本发布用 `ALIYUN::FC3::FunctionVersion`，见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)。

## 依赖与引用

- `ServiceName`（String，必填）：所属服务。同栈新建时对已声明 `ALIYUN::FC::Service` 资源 `Fn::GetAtt` 取 `ServiceName`；复用已有服务时由参数传入并 `Ref`。服务写法见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)。
- `VersionId`（主版本）与 `AdditionalVersion`（灰度版本）：均为已发布的服务版本 ID。同栈发布时对 `ALIYUN::FC::Version` 资源 `Fn::GetAtt` 取 `VersionId`；复用已有版本时由参数传入并 `Ref`。服务与版本须在部署时真实存在，属账号侧事实，离线校验不能证明。
- 下游消费：旧版触发器的可选 `Qualifier`（见[旧版事件触发器](knowledge://clouds/aliyun/products/fc3/legacy-fc-trigger.md)）与旧版预留配置的必填 `Qualifier`（见[预留实例配置](knowledge://clouds/aliyun/products/fc3/provisionconfig.md)）都可指向别名；引用同栈新建的别名时对其 `Fn::GetAtt` 取 `AliasName`，并保证部署时别名已存在。

## 命名、取值与更新约束

官方类型页属性表与资源 schema 摘要载明（[属性与返回值定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-alias#concept-2454767)）：

- `AliasName`（String，必填，允许更新）：只能以字母或下划线开头，长度 1~128 个字符。
- `Description`（String，可选，允许更新）：长度 1~256 个字符。
- `ServiceName`（String，必填，不允许更新）：资源 schema 摘要标注长度 1~128 个字符，类型页属性表对该字段未列约束，精确边界以资源 schema 为准。换绑服务不能原地改，需按新建/替换资源规划，不要假设改 `ServiceName` 能随栈更新生效。
- `VersionId`（String，可选，允许更新）：别名指向的主版本，切换版本即更新此字段。缺省时指向哪个默认版本官方摘录未载明，不要假设默认值，需要该行为时查官方类型页与 FC 别名文档。
- 灰度分流：`AdditionalVersion`（String，可选，允许更新）不能与主版本一致；`AdditionalWeight`（Integer，可选，允许更新）取值 0~100，为灰度版本的流量权重。两个灰度字段是否必须成对写入、缺省权重与完整分流语义摘录未载明，按官方类型页核对，不要自行补全。
- 除 `ServiceName` 外，其余属性均允许更新：切换主版本、调整灰度版本与权重可经栈更新完成，无需新建别名。
- 可选字段（`Description`、`VersionId`、`AdditionalVersion`、`AdditionalWeight`）仅在业务明确要求时写入，不主动补默认值或空值；完整属性表与可运行示例见[官方类型页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-alias)。

## 输出引用

`Fn::GetAtt` 返回值完整列表：`VersionId`（版本 ID）、`ServiceName`（服务名称）、`AliasName`（别名）。输出别名名称如 `"Value": {"Fn::GetAtt": ["<别名逻辑ID>", "AliasName"]}`；第一个元素须与本资源在 `Resources` 中声明的逻辑 ID 逐字一致。下游资源引用别名时同样取 `AliasName`。这三个是本管理资源的输出，不要与数据源的列表输出 `AliasNames`、`Aliases` 混用；FC3 版本类型的返回值是另一套字段，也不要套用到本资源。

最短局部片段（占位符；服务同栈新建时 `ServiceName` 改为 `Fn::GetAtt`，灰度字段按需追加）：

```json
{
  "Type": "ALIYUN::FC::Alias",
  "Properties": {
    "ServiceName": {"Ref": "<服务名参数>"},
    "AliasName": {"Ref": "<别名名参数>"}
  }
}
```

## 易错边界

- 给本类型写 `FunctionName` 定位函数，或把它套到 FC3 函数上：官方类型页仅列上述六个属性，没有函数名属性，且仅适用旧版体系。
- 可静态核对的错误：缺 `ServiceName` 或 `AliasName`；传入的 `ServiceName` 长度不在 1~128；`AliasName` 非字母/下划线开头或超 128 字符；`Description` 超 256 字符；`AdditionalWeight` 超出 0~100 或非整数；`AdditionalVersion` 与主版本一致——静态核对时先比对主/灰版本两者的引用目标是否指向同一版本。
- 以为 `ServiceName` 可原地更新换服务，或为查询别名列表而声明本资源，都是误用。
- 服务、主版本与灰度版本是否真实存在、别名名称是否已被占用、调用权限与分流实际效果属账号侧事实，模板与离线校验只能核对结构与引用，需由部署方在目标账号核实。
- 字段未覆盖或存疑时查官方类型页，或按完整类型名 `ALIYUN::FC::Alias` 查询资源定义，不要凭 FC API/SDK 参数名推断层级。
