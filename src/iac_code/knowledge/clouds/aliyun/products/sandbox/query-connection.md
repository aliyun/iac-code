# 查询沙箱连接信息与复用已有沙箱

本页组织 `DATASOURCE::Sandbox::SandboxConnection` 的使用决策；需要全新实例时先按[创建与配置智能体沙箱](knowledge://clouds/aliyun/products/sandbox/create-sandbox.md)创建。

## 何时查询

- 沙箱已由其他栈或外部流程创建，模板只需要它的访问端点或访问令牌。
- 同栈创建后需要连接信息：先声明沙箱资源，再由数据源引用其 `SandboxId`。
- 不要把查询当作续期或唤醒手段：查询不创建实例、不恢复沙箱、不延长存活时间，已到期的沙箱不会因查询重新可用；续期要在创建侧管理 `Timeout`（见创建专题）。

## SandboxId 的两种来源

`SandboxId`（string，必填，Length Min 1 即非空）指向已存在的沙箱（[资源目录摘录](https://help.aliyun.com/zh/ram/product-overview/services-that-work-with-ram)）：

- **同栈创建**：`{"Fn::GetAtt": ["<沙箱逻辑ID>", "SandboxId"]}`，隐式依赖保证先创建后查询；引用无法表达的顺序用 `DependsOn` 显式声明。
- **外部已有实例**：经 `String` 参数 `Ref` 传入，实例存在性由调用方保证；此时模板可只声明数据源，不创建沙箱资源。

`SandboxId` 既是输入属性又是返回属性：`Properties` 中填写的是查询目标，`Fn::GetAtt` 取回的是查询结果，勿混淆两种用途。

最小局部片段（仅示意属性引用；查询外部实例时把 `SandboxId` 改为 `{"Ref": "<沙箱ID参数名>"}`）：

```json
"Properties": {
  "ConnectionConfig": {"Ref": "<Json参数名>"},
  "SandboxId": {"Fn::GetAtt": ["<沙箱逻辑ID>", "SandboxId"]}
}
```

## 按参数切换路径

新建与复用两条路径按参数取值切换时，在 `Conditions` 中定义条件，并在相应资源与输出条目上声明 `Condition`；引用的条件必须已定义。最小片段：

```json
"Conditions": {
  "<条件名>": {"Fn::Equals": [{"Ref": "<模式参数>"}, "<目标值>"]}
}
```

对应资源或输出条目加 `"Condition": "<条件名>"`。通用条件语法见入口链接的 ROS 模板最佳实践。

## 连接配置必须显式给出

数据源不继承沙箱资源的连接配置，漏写会缺必填项；修改该属性同样会替换数据源资源。同栈场景让两处引用同一个 `Json` 参数（`NoEcho: true`）；内部键示例、HTTPS 与 TLS 校验等操作判断统一见创建专题「连接配置怎么给」，不在本页重复。

## 刷新策略怎么定

`RefreshOptions`（string，可选）决定栈更新时数据源是否重新查询，schema `AllowedValues` 仅 `Always`（每次栈更新都刷新）与 `Never`（栈更新时不刷新）。连接信息的新鲜度对业务重要时显式设 `Always`，不需要刷新时用 `Never`；需要确定行为时显式写入，不依赖未经核对的默认值。完整语义与默认值在摘录中被截断，以 [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 的资源定义为准。

## 输出与凭证取舍

- 返回属性：`AccessEndpoint`（访问端点）、`SandboxId`、`EnvdAccessToken`（访问令牌，敏感）。
- `AccessEndpoint`、`SandboxId` 可按需声明为栈 `Outputs`；输出命名与 `Label` 等规范遵循入口链接的 ROS 最佳实践。
- `EnvdAccessToken` 按入口「关键约束」的凭证规则处理，不声明为普通栈输出。

## 易错边界

- 漏写 `ConnectionConfig`：数据源不会自动继承沙箱资源的配置。
- 把查询当创建或续期：数据源不创建实例、不恢复沙箱、不延长存活时间。
- `SandboxId` 指向尚未创建的实例：同栈场景必须经 `Fn::GetAtt` 建立依赖；外部实例的存在性由调用方保证。
- 排查连接失败的顺序：先确认沙箱是否仍在 `Timeout` 存活期内（到期独立于栈，见创建专题），再核对 `SandboxId` 来自正确实例、连接配置与该沙箱创建时使用的服务环境一致。
- 把 `EnvdAccessToken` 明文输出到栈输出或日志。
