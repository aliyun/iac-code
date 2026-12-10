# 新建与复用用户授权配置

返回 [AppFlow 产品入口](knowledge://clouds/aliyun/products/appflow/appflow.md)。

用户授权配置（官方称凭据管理，AuthConfig）保存访问外部系统所需的认证信息，如用户名、密码、API 密钥（[产品简介](https://help.aliyun.com/zh/compute-nest/appflow/)）。控制台配置执行动作节点时，可以选择已有凭证或新建凭证（[创建连接流](https://help.aliyun.com/zh/compute-nest/create-a-connection-flow)）；在 ROS 中对应两类操作：新建用写入型资源 `ALIYUN::AppFlow::UserAuthConfig`，复用已有配置用只读数据源 `DATASOURCE::AppFlow::UserAuthConfigs`。

## 新建授权配置：ALIYUN::AppFlow::UserAuthConfig

何时采用：需要在调用方已有的连接器下创建一份新授权配置，并把配置 ID 交给下游使用。

- 三项必填，缺一不可：`Properties.AuthConfig`（map，凭证/鉴权配置详情）、`Properties.AuthConfigName`（string，配置名称）、`Properties.ConnectorId`（string，已存在连接器的 ID）。官方属性表未列出可选属性，不虚构可选字段或补齐默认值。
- `AuthConfig` 的内部键结构由连接器的鉴权方式决定，离线资料未核实；写入前查官方 schema 或对应连接器文档：[ALIYUN::AppFlow::UserAuthConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-appflow-userauthconfig)。名称长度/字符约束同样未核实，需要时查 schema。
- 更新行为不同：官方属性表中 `AuthConfig`、`AuthConfigName` 允许更新，`ConnectorId` 不允许更新；栈更新要换连接器时不能直接改该属性，需按官方 schema 确认替换行为。
- 敏感鉴权内容建议整体引用 `Json` 类型参数，并按用户要求设置 `NoEcho: true` 避免栈信息回显；`NoEcho` 是 `Parameters` 下该参数定义内的元数据，不是资源属性。
- 输出属性（`Fn::GetAtt` 可取）：`AuthConfigId`（新建配置 ID）、`AuthConfig`（创建后的配置详情）。输入 `Properties.AuthConfig` 与输出 `AuthConfig` 同名不同义；输出类型与结构未核实，逐字段使用前查官方 schema。
- 最短局部片段（占位符交付时替换为用户指定名称；鉴权内容参数按上文用 `Json` 类型并按需 `NoEcho`）：

```json
"Resources": {
  "<AuthConfigLogicalId>": {
    "Type": "ALIYUN::AppFlow::UserAuthConfig",
    "Properties": {
      "AuthConfig": { "Ref": "<AuthConfigParam>" },
      "AuthConfigName": { "Ref": "<AuthConfigNameParam>" },
      "ConnectorId": { "Ref": "<ConnectorIdParam>" }
    }
  }
},
"Outputs": {
  "<AuthConfigIdOutput>": { "Value": { "Fn::GetAtt": ["<AuthConfigLogicalId>", "AuthConfigId"] } }
}
```

## 复用已有授权配置：DATASOURCE::AppFlow::UserAuthConfigs

何时采用：连接器下已存在授权配置（无论是否由本栈创建），模板只需读取其 ID 或详情。数据源只读取云上已有数据，不创建、不修改授权配置，本身也不依赖 Flow 资源。

- 必填 `Properties.ConnectorId`（string）；查询有结果的前提是该连接器下已存在授权配置。
- 可选 `Properties.AuthConfigNames`（list）按配置名称过滤，列表项为名称字符串，使用时条目数 1–20（Length Min 1 / Max 20）。
- 可选 `Properties.RefreshOptions`（string）只在栈更新场景生效，枚举 `Always` / `Never`：`Always` 表示每次栈更新都重新查询刷新数据源，`Never` 表示栈更新时不刷新，默认 `Never`（[DATASOURCE::AppFlow::UserAuthConfigs](https://help.aliyun.com/zh/ros/developer-reference/datasource-appflow-userauthconfigs)）。
- 输出属性（`Fn::GetAtt` 可取）：`AuthConfigIds`（查询到的配置 ID 列表）、`AuthConfigs`（查询到的配置信息）。元素类型与内部结构未核实，逐字段使用前查官方 schema，不凭字段名推断。

## 同栈先创建、后查询与条件创建

- 数据源只能查到已创建成功的配置。属性或输出中通过 `Ref` / `Fn::GetAtt` 引用另一资源时，ROS 形成隐式依赖，先处理被引用方；先后顺序无法用属性引用表达时（如先新建授权配置再查询），用 `DependsOn` 指向写入资源。
- 条件创建授权配置或数据源时，资源与引用其输出的 `Outputs` 使用同一 `Condition`；条件不满足时数据源不执行查询，依赖其输出的其他资源或输出也应置于一致的条件之下。条件部署通用写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- `Fn::GetAtt` 必须指向对应资源自己的输出清单：新建资源取 `AuthConfigId` / `AuthConfig`，数据源取 `AuthConfigIds` / `AuthConfigs`，不得跨资源取属性；单数 `AuthConfigId` 与复数 `AuthConfigIds` 不可混淆。
- 授权配置信息若要写进 Flow 的 `Template` / `Parameters`，内部键与层级未核实，先查官方 schema，见[创建与更新 AppFlow 流程](knowledge://clouds/aliyun/products/appflow/flow-lifecycle.md)。
