# 取得集群访问凭证（DATASOURCE::CS::ClusterUserKubeconfig）

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。

该数据源按集群 ID 查询 kubeconfig，常用于在输出中给出集群访问凭证；只读，不创建资源。集群资源自身也返回 kubeconfig，凭证来源按用户指定选择；需要控制内网/公网凭据与有效期时用本数据源。

## 依赖与访问路径的决定

- `ClusterId` 必填：`Ref` 既有集群参数或本模板集群资源，也可 `Fn::GetAtt` 取集群资源的 `ClusterId`。引用新建集群即形成隐式依赖，未直接引用时须显式 `DependsOn` 指向集群资源（只能指向本模板已声明资源）。
- `PrivateIpAddress` 决定取哪条路径的凭证：`true` 仅取内网连接 kubeconfig，`false`（默认）仅取公网连接。选公网前确认集群已开启 API Server 公网端点（集群侧 `EndpointPublicAccess`）；集群未开启公网端点或属内网访问场景时设 `true`。
- `TemporaryDurationMinutes` 为临时 kubeconfig 有效期，单位分钟，取值 15~4320；不指定时由系统确定有效期，实际过期时间经 `Expiration` 返回。
- `RefreshOptions` 为栈更新时的刷新策略：`Never`（默认，不刷新）/ `Always`（刷新），仅在用户明确要求时写入，不主动补默认值。

## 输出与敏感边界

- 返回属性为 `ClusterId`、`Config`（kubeconfig 内容）、`Expiration`（过期时间，RFC 3339 格式 UTC）。输出凭证用 `Fn::GetAtt` 取数据源资源的属性，最短局部结构（占位符）：

```json
"Outputs": {
  "<输出名>": {"Value": {"Fn::GetAtt": ["<kubeconfig数据源逻辑ID>", "Config"]}}
}
```

- kubeconfig 属敏感凭证，写入输出会随资源栈暴露，仅在用户明确要求时输出并控制共享范围，避免写入日志或公开渠道；凭据类输入一律经参数引用传入，不硬编码明文密码或 kubeconfig。
- 集群资源返回的 `DefaultUserKubeConfig` 与 `PrivateUserKubConfig`（官方拼写无 e）同样敏感，属性名不要凭直觉改写；不得对官方未列出的属性使用 `Fn::GetAtt`。
- 查询发生在资源栈执行时，仅生成模板与离线校验不得声称已获取凭证。

## 官方资料

- https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusteruserkubeconfig
- https://www.alibabacloud.com/help/en/ros/developer-reference/datasource-cs-clusteruserkubeconfig
