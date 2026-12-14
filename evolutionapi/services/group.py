# -*- coding: utf-8 -*-
"""Grupo: criação, participantes, convite, configurações, saída."""

from urllib.parse import quote


class GroupService:
    def __init__(self, client):
        self._c = client

    def create(self, instance, subject, participants):
        return self._c.http.post("group/create/%s" % quote(instance, safe=""),
                                 data={"subject": subject, "participants": participants})

    def find_info(self, instance, group_jid):
        return self._c.http.get("group/findGroupInfos/%s?groupJid=%s"
                                % (quote(instance, safe=""), quote(group_jid, safe="")))

    def fetch_all(self, instance, get_participants=False):
        return self._c.http.get("group/fetchAllGroups/%s?getParticipants=%s"
                                % (quote(instance, safe=""), "true" if get_participants else "false"))

    def participants(self, instance, group_jid):
        return self._c.http.get("group/participants/%s?groupJid=%s"
                                % (quote(instance, safe=""), quote(group_jid, safe="")))

    def update_subject(self, instance, group_jid, subject):
        return self._c.http.post("group/updateGroupSubject/%s" % quote(instance, safe=""),
                                 data={"groupJid": group_jid, "subject": subject})

    def update_picture(self, instance, group_jid, image):
        return self._c.http.post("group/updateGroupPicture/%s" % quote(instance, safe=""),
                                 data={"groupJid": group_jid, "image": image})

    def update_description(self, instance, group_jid, description):
        return self._c.http.post("group/updateGroupDescription/%s" % quote(instance, safe=""),
                                 data={"groupJid": group_jid, "description": description})

    def update_participant(self, instance, group_jid, participants, action="add"):
        """action: add | remove | promote | demote."""
        return self._c.http.post("group/updateParticipant/%s" % quote(instance, safe=""),
                                 data={"groupJid": group_jid, "action": action,
                                       "participants": participants})

    def update_setting(self, instance, group_jid, action="announcement"):
        """action: announcement | not_announcement | locked | unlocked."""
        return self._c.http.post("group/updateSetting/%s" % quote(instance, safe=""),
                                 data={"groupJid": group_jid, "action": action})

    def toggle_ephemeral(self, instance, group_jid, expiration):
        return self._c.http.post("group/toggleEphemeral/%s" % quote(instance, safe=""),
                                 data={"groupJid": group_jid, "expiration": expiration})

    def invite_code(self, instance, group_jid):
        return self._c.http.get("group/inviteCode/%s?groupJid=%s"
                                % (quote(instance, safe=""), quote(group_jid, safe="")))

    def revoke_invite_code(self, instance, group_jid):
        return self._c.http.post("group/revokeInviteCode/%s" % quote(instance, safe=""),
                                 data={"groupJid": group_jid})

    def invite_info(self, instance, invite_code):
        return self._c.http.get("group/inviteInfo/%s?inviteCode=%s"
                                % (quote(instance, safe=""), quote(invite_code, safe="")))

    def accept_invite(self, instance, invite_code):
        return self._c.http.get("group/acceptInviteCode/%s?inviteCode=%s"
                                % (quote(instance, safe=""), quote(invite_code, safe="")))

    def send_invite(self, instance, group_jid, numbers, description=None):
        corpo = {"groupJid": group_jid, "numbers": numbers}
        if description:
            corpo["description"] = description
        return self._c.http.post("group/sendInvite/%s" % quote(instance, safe=""), data=corpo)

    def leave(self, instance, group_jid):
        return self._c.http.delete("group/leaveGroup/%s?groupJid=%s"
                                   % (quote(instance, safe=""), quote(group_jid, safe="")))
