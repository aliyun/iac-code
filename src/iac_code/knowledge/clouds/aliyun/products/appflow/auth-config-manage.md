# 新建与复用用户授权配置

返回 [AppFlow 产品入口](knowledge://clouds/aliyun/products/appflow/appflow.md)。本页覆盖授权配置（凭据）的创建与查询两类操作的选型、依赖与易错边界；流程侧见[创建与更新连接流](knowledge://clouds/aliyun/products/appflow/flow-create-update.md)。

## 选型：新建还是查询复用

- 在已有连接器下新建一份凭据：用写入型资源 `ALIYUN::AppFlow::UserAuthConfig`，创建后把输出 `AuthConfigId` 交给下游。
- 复用已有凭据（包括该资源已创建的）：用只读数据源 `DATASOURCE::AppFlow::UserAuthConfigs` 查询后把结果交给下游。
- 两者不可互相替代：数据源不创建、不修改配置，写入资源也不返回已有凭证的列表。两类操作都依赖已存在的连接器；连接器本身的 ROS 类型未在本页核实，需要时查官方资源目录。

## 新建：ALIYUN::AppFlow::UserAuthConfig

字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-userauthconfig)。

- 三项全部必填：`Properties.AuthConfig`（map，凭证配置）、`Properties.AuthConfigName`（string，凭证名称）、`Properties.ConnectorId`（string，连接器 ID）。官方属性表未列出可选属性，不得虚构可选字段；名称长度/字符约束未核实，需要时查官方 schema。
- `AuthConfig` 的内部键结构由连接器的鉴权方式决定。常见连接器鉴权方式有 Basic Auth、Bearer Token、AppCode，平台另提供默认的无鉴权方式，完整清单与各自参数说明见[连接器鉴权方式说明](https://help.aliyun.com/zh/compute-nest/connector-authentication-method-description/)；具体键结构写入前查官方 schema 或目标连接器文档，不得凭字段名或 API/SDK 参数名推断。
- 敏感鉴权内容建议整体经 `Json` 类型参数引用传入，并按需求设置 `NoEcho: true`，以隐藏栈参数的回显值；栈输出用 `AuthConfigId`，避免通过输出 `AuthConfig` 暴露凭证内容。
- 更新行为（官方属性表「允许更新」列）：`AuthConfig`、`AuthConfigName` 允许更新；`ConnectorId` 不允许更新。更换连接器时不要假设可原地更新，按官方文档确认更新/替换语义；连接器归属应在创建期定好。
- 输入属性 `Properties.AuthConfig` 与输出属性 `AuthConfig` 同名不同义：前者是写入的配置内容，后者是创建后可读取的配置详情。`Fn::GetAtt` 可取 `AuthConfig`、`AuthConfigId`；输出的类型与内部结构未核实，逐字段使用前查官方 schema。

最短局部片段（占位符仅示意结构，非完整模板；`<AuthConfigJsonParam>` 应为 `Json` 类型参数并按需求设置 `NoEcho: true`）：

```json
"<AuthConfigLogicalId>": {
  "Type": "ALIYUN::AppFlow::UserAuthConfig",
  "Properties": {
    "AuthConfig": { "Ref": "<AuthConfigJsonParam>" },
    "AuthConfigName": { "Ref": "<AuthConfigNameParam>" },
    "ConnectorId": { "Ref": "<ConnectorIdParam>" }
  }
}
```

## 查询：DATASOURCE::AppFlow::UserAuthConfigs

字段完整定义见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-appflow-userauthconfigs)。

- `Properties.ConnectorId`（string）必填，由调用方提供；查询有结果的前提是该连接器下已存在授权配置。查询为空时先核对连接器 ID 与既有配置，而不是把数据源改成创建操作。
- `Properties.AuthConfigNames`（list）可选，按授权配置名称过滤，列表项为名称字符串；使用时条目数 1–20（Length Min 1 / Max 20）。
- `Properties.RefreshOptions`（string）可选，仅在栈更新场景生效：`Never` 表示栈更新时不刷新数据源，`Always` 表示栈更新时总是刷新；默认值为 `Never`（官方示例 `Default: Never`）。需要查询结果跟随云上凭证变化时显式设为 `Always`，否则栈更新后可能仍使用旧查询结果。
- `Fn::GetAtt` 可取 `AuthConfigIds`（查询到的配置 ID 列表）、`AuthConfigs`（查询到的配置详情列表）；元素类型与内部结构未核实，逐字段使用前查官方 schema，不得凭字段名推断。

最短局部片段（占位符仅示意结构，非完整模板）：

```json
"<AuthConfigsLogicalId>": {
  "Type": "DATASOURCE::AppFlow::UserAuthConfigs",
  "Properties": { "ConnectorId": { "Ref": "<ConnectorIdParam>" } }
}
```

## 同栈顺序：先创建、后查询

同一模板中数据源要读取新建的授权配置，只能查到已创建成功的配置；「先创建、后查询」的顺序无法用属性引用表达时，用 `DependsOn` 指向写入资源。`Ref` / `Fn::GetAtt` 引用会形成隐式依赖，ROS 先处理被引用方；通用依赖写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界与查询入口

- `AuthConfigId` 是单个新建配置的 ID（写入资源输出），`AuthConfigIds` 是查询结果 ID 列表（数据源输出）；`Fn::GetAtt` 必须指向对应资源自己的输出清单，不得跨资源混用或混淆单复数。
- Flow 与授权配置没有属性级绑定；授权信息写入 Flow `Template` / `Parameters` 的结构未核实，见[创建与更新连接流](knowledge://clouds/aliyun/products/appflow/flow-create-update.md)。
- 未核实项（`AuthConfig` 内部键结构、`AuthConfigName` 长度约束、各输出的类型与元素结构、各资源 `Ref` 返回值、凭据 ID 写入 Flow 的属性路径）：查 `GetResourceType` schema 或上述官方文档，无法确认时在交付说明中写明，不臆造。
