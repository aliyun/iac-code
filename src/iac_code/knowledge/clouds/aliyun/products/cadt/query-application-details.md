# 按应用 ID 查询应用详情（CADT）

返回主入口：[云速搭 CADT（BPStudio）](knowledge://clouds/aliyun/products/cadt/cadt.md)。

## 何时采用

- 用户已有 CADT 应用（无论是否本栈创建，例如在控制台或其他栈中创建），需要在 ROS 模板中读取该应用的状态、名称、资源组等详情，用于输出或供其他资源引用：声明 `DATASOURCE::BPStudio::Application`。
- 该数据源只读，不创建、修改或部署应用，也不代表运行时健康已验证。与相邻操作的区分：
  - 新建应用：用 `ALIYUN::BPStudio::Application` 依据模板创建，见[创建 CADT 应用与查询模板](knowledge://clouds/aliyun/products/cadt/create-application.md)；本数据源不能替代创建。同栈新建的应用直接引用创建资源的 `Fn::GetAtt` 输出即可，无需再加详情数据源。
  - 查询模板元数据：用 `DATASOURCE::BPStudio::Template` 按 `TemplateId` 查询；本数据源按 `ApplicationId` 查询的是应用详情，不是模板详情。查询键与可用输出都不可混用。

## 依赖与查询条件

依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-application)与 ROS 资源目录属性摘要核对：

- `ApplicationId`（String，必填）：要查询的应用 ID，是唯一必填查询条件，需指向已存在的 CADT 应用。可由调用方参数提供（`Ref` 已声明的 String 参数），也可引用同栈创建应用资源的 `ApplicationId` 输出。缺失不满足 schema 约束；本页不验证该应用的存在性与访问权限。
- `RefreshOptions`（String，可选）：资源栈更新时数据源的刷新策略，仅两个有效值：
  - `Never`（默认值）：更新栈时从不刷新数据源，输出沿用已有查询结果；栈更新期间读到的应用状态可能是旧值。
  - `Always`：每次更新栈时都重新查询应用详情。

  取舍：只读取应用 ID 等一次性标识时，默认 `Never` 即可；需要在栈更新时拿到最新 `Status` 等易变详情（例如应用状态可能已变化、下游引用依赖最新状态），显式设为 `Always`。不写该属性即采用默认 `Never`，仅在需要控制刷新行为时写入，不主动补默认值。该属性仅影响栈更新时的数据源刷新行为，不影响应用本身。

两个属性均为 `Resources.<逻辑ID>.Properties` 的直接 String 标量，无嵌套配置对象或列表项。

## 输出引用

`Fn::GetAtt` 可用输出仅限以下五项，不得引用列表之外的属性：

- `Status`：应用状态（状态取值枚举未在离线摘录中给出，不推断完整枚举）。
- `ApplicationName`：应用名。
- `ResourceGroupId`：资源组 ID。
- `ImageUrl`：数据库中图片地址（官方描述）。
- `ApplicationId`：应用 ID。

输入 `ApplicationId` 是查询条件，输出 `ApplicationId` 是回读结果，同名不同义。本数据源没有 `TemplateId`、`TopoUrl`、`TemplateName`、`CreateTime`、`Description` 输出，不得从模板数据源或应用资源的输出列表照搬；与创建资源 `ALIYUN::BPStudio::Application` 相比，详情数据源多 `Status`、少 `TemplateId`，两者输出列表不可互换。需要模板元数据时改用模板数据源。

## 按环境条件启用查询

- 本数据源的 `Properties` 只有 `ApplicationId` 与 `RefreshOptions`（见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-application)），没有环境、模式或部署阶段属性。「只在某个环境读取已有应用」属于模板层设计：由调用方提供的环境参数与 `Conditions` 决定，数据源侧仍只按 `ApplicationId` 查询，不要为此臆造属性或把环境值写进 `Properties`。
- 让数据源资源与引用它的输出使用同一个条件名，使查询与输出的启用范围保持一致；只给资源加条件、输出不加，会让两者的启用范围脱节。
- `Condition` 与 `Type`、`Properties` 同级，写在资源对象或输出对象上，不是 `Properties` 内的属性（模板层条件语法见[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)）。条件只决定该资源/输出是否参与本次栈操作，不改变查询键语义与可用输出列表，也不影响 `RefreshOptions` 的作用时机（仍只在栈更新时生效）。

## 最小查询片段与输出声明

以下仅为 `Resources` 内的资源片段与 `Outputs` 内的输出片段，不是完整模板。`AppIdParam` 为调用方另行声明的 String 参数，不预设默认值；`AppQuery`、`AppStatus`、`AppId` 为示例占位符名称。

`Resources` 片段：

```json
"AppQuery": {
  "Type": "DATASOURCE::BPStudio::Application",
  "Properties": {
    "ApplicationId": { "Ref": "AppIdParam" }
  }
}
```

`Outputs` 片段：

```json
"AppStatus": { "Value": { "Fn::GetAtt": ["AppQuery", "Status"] } },
"AppId": { "Value": { "Fn::GetAtt": ["AppQuery", "ApplicationId"] } }
```

- 默认不写 `RefreshOptions`，即按 `Never` 处理；需要每次栈更新重新查询时，在 `Properties` 中加 `"RefreshOptions": "Always"`。
- 输出可替换为 `ApplicationName`、`ResourceGroupId`、`ImageUrl` 中任一合法输出属性；被取属性必须在上方输出列表内。
- 片段只表达查询与输出引用，不宣称部署或运行时结果，查询到的取值以实际应用为准。

## 易错边界

- 把 `ApplicationId` 误填成模板 ID：查模板用 `DATASOURCE::BPStudio::Template`，两者查询对象不同。
- 默认 `Never` 下栈更新不会刷新详情：排查「Status 与实际不一致」时先确认刷新策略，而不是认定查询失败；依赖最新 `Status` 的设计要显式写 `Always`。
- `Status` 只是 CADT 记录的应用状态回读，不代表资源部署成功或运行时健康；本数据源也不触发部署，不能当作创建或部署应用的手段。
- `RefreshOptions` 取 `Always`/`Never` 之外的值、引用上述五个输出之外的属性、或缺少必填 `ApplicationId`，均不合规。
- 查询依赖应用已存在；本页不验证应用存在性、权限或运行时状态。
