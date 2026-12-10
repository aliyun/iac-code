# 创建 RUM 真实用户监控应用

`ALIYUN::ARMS::Rum` 在栈内创建一个 RUM（Real User Monitoring）应用，面向前端/客户端采集真实用户体验数据，适合把新建监控应用纳入同一套基础设施交付。资源随栈生命周期管理，无前置资源依赖，创建即可用；创建后通过 `Fn::GetAtt` 获取返回属性，供接入配置或输出使用。应用已存在、只需要读取信息时不要用它重复创建（复用判断见主入口「核心选型」）。资源定义与完整属性表：https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-rum#concept-6366590

## 按应用类型决定必填项

- 所有类型都必填 `AppName`（应用名称，最长 64 字符）与 `SiteType`（应用类型，小写枚举 `web`、`miniapp`、`ios`、`android`），共同确定「监控哪个前端应用、以什么形态接入」。`SiteType` 改变的是接入端形态，不是监控等级或规格；枚举区分大小写，写成 `Web`、`Android` 等不合法。
- `SiteType` 为 `android` 时必须提供 `PackageName`（Android 应用包名）；`web`、`miniapp`、`ios` 不需要该属性，不要为「字段齐全」而补写。
- 通过参数传入 `AppName` 时，参数级长度约束（如 `MaxLength`）不应超过 64 字符，避免通过参数校验却超出产品限制的输入。参数约束是模板输入约束，不改变产品字段限制。

Android 端条件必填的最小局部片段（参数名由调用方决定）：

```json
"Properties": {
  "AppName": { "Ref": "<AppNameParam>" },
  "SiteType": "android",
  "PackageName": { "Ref": "<PackageNameParam>" }
}
```

## 可选能力按需启用

只写必填、条件必填与用户要求的属性，不主动补齐可选默认值；用户文字明确指定的取值即使等于默认值也显式写入。

- `Tags`：绑定标签，列表最多 20 项（`Length.Max = 20`），每项为键值对；官方摘要未展开列表项子字段名，需要写标签时先经 ROS `GetResourceType` 或官方资源文档确认嵌套结构，不得凭 API/SDK 参数名推断（查询路径见[编写判断、字段查询与校验](knowledge://clouds/aliyun/products/arms/authoring-and-validation.md)）。
- `AppGroup`（应用分组）、`ResourceGroupId`（资源组）：把应用纳入既有组织与计费/权限划分，需要与现有资源治理口径一致时才填写。
- `NickName`（昵称）、`Description`（描述）、`Language`（编程语言）：展示与说明性信息，不影响应用能否创建，仅在用户要求或场景需要时填写。
- `RealRegionId`：应用所在地域，可留空或设置为华东 2 金融云（China East 2 Finance）；摘要未给出具体取值字符串，使用前经官方 schema 确认，不得推断其他地域取值。
- `Source` 为保留参数，不主动填写。

## 资源依赖与输出

- 所有可写属性直接位于 `Properties` 下，除 `Tags` 为列表外均为字符串，无嵌套配置对象。
- 合法 `Fn::GetAtt` 返回属性：`CdnDomain`、`Endpoint`、`Pid`，形如 `{"Fn::GetAtt": ["<资源逻辑ID>", "Pid"]}`；各返回字段的详细语义以官方资源文档为准。返回属性只能读取，不能写回 `Properties`。
- `Pid` 是本 RUM 应用的标识，未经确认不要当作 XTrace 应用的查询条件（跨资源边界见主入口「核心选型」）。
- 按条件创建时，资源与引用其属性的输出挂同一 `Condition`：规则见[编写判断、字段查询与校验](knowledge://clouds/aliyun/products/arms/authoring-and-validation.md)，最小写法见[复用已有 XTrace 应用](knowledge://clouds/aliyun/products/arms/query-xtrace-app.md)。

## 易错边界

- Android 应用漏写 `PackageName`，或给非 Android 类型补写包名。
- 把 `Pid`、`Endpoint`、`CdnDomain` 当作可写输入。
- 标签超过 20 项，或凭 API 参数名臆造 `Tags` 列表项字段。
- 未确认取值字符串就填写 `RealRegionId`。
- `Tags`、`ResourceGroupId` 在本资源是可写输入，在数据源中是只读输出，方向差异详见[复用已有 XTrace 应用](knowledge://clouds/aliyun/products/arms/query-xtrace-app.md)。
