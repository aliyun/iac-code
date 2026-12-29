# ACK 静态 OSS 卷的 RRSA 挂载身份

## 默认挂载

ACK 使用 ossfs 1.0 静态卷时，可以通过 RRSA 挂载 OSS，无需保存长期 AccessKey。要求集群版本至少 1.26、CSI 版本至少 1.30.4，并在集群开启 RRSA。

为挂载角色选择集群的 OIDC 身份提供商 `ack-rrsa-<cluster_id>`。默认由 ossfs 客户端扮演角色，信任策略用 `StringEquals` 将 `oidc:sub` 限定为 `system:serviceaccount:ack-csi-fuse:csi-fuse-ossfs`。仅使用挂载目录的业务 Pod 的 ServiceAccount 不决定这个值。

在 PV 的 `spec.csi.volumeAttributes` 设置 `authType: rrsa` 和挂载角色名 `roleName`。信任条件决定谁能扮演角色，角色权限另按挂载需要限定到目标 Bucket 和对象范围。

## 自定义挂载身份

挂载客户端命名空间固定为 `ack-csi-fuse`。在此预建名称以 `csi-fuse-` 开头的 ServiceAccount，把名称写入 PV 的 `spec.csi.volumeAttributes.serviceAccountName`，并同步将角色信任条件 `oidc:sub` 改为 `system:serviceaccount:ack-csi-fuse:<自定义名称>`。只改业务 Pod 的服务账号不会切换挂载身份。

## 应用直接访问 OSS

业务进程不经挂载，直接通过 SDK 使用 RRSA 时，按应用 Pod 实际使用的 ServiceAccount 配置 `oidc:sub`，格式为 `system:serviceaccount:<业务命名空间>:<业务服务账号>`。挂载角色的权限不会自动授予应用 SDK。

参考 [ossfs 1.0 静态卷](https://help.aliyun.com/zh/ack/ack-managed-and-ack-dedicated/user-guide/mount-statically-provisioned-oss-volumes)、[自定义挂载身份](https://help.aliyun.com/zh/ack/ack-managed-and-ack-dedicated/user-guide/faq-about-oss-volumes-1#65c4c04f5fvuj)、[Pod 使用 RRSA](https://help.aliyun.com/zh/ack/ack-managed-and-ack-dedicated/user-guide/use-rrsa-to-authorize-pods-to-access-different-cloud-services)。
